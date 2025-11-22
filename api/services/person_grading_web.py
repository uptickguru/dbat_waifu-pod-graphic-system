"""
Person Grading Web Interface for LoRA Training
Simple Flask web app for human validation of AI-graded images
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import sqlite3
from pathlib import Path
from datetime import datetime
import logging
from typing import Dict, List, Optional

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PersonGradingWebInterface:
    def __init__(self, db_path: str = "data/lora_training.db", image_base_path: str = "root/output"):
        self.db_path = db_path
        self.image_base_path = Path(image_base_path)
        self.current_session = None
        self.grading_data = {}
        
    def get_images_for_grading(self, session_id: str, limit: int = 50) -> List[Dict]:
        """Get images that need person grading"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT ti.id, ti.image_path, ti.ai_rating, ti.technical_score, 
                   ti.aesthetic_score, ti.adult_score, ti.content_type, ti.metadata
            FROM training_images ti
            JOIN training_sessions ts ON ti.session_id = ts.id
            WHERE ts.id = ? AND ti.person_grade IS NULL
            ORDER BY ti.ai_rating DESC
            LIMIT ?
        ''', (session_id, limit))
        
        images = []
        for row in cursor.fetchall():
            images.append({
                'id': row[0],
                'path': row[1],
                'ai_rating': row[2],
                'technical_score': row[3],
                'aesthetic_score': row[4],
                'adult_score': row[5],
                'content_type': row[6],
                'metadata': json.loads(row[7]) if row[7] else {}
            })
        
        conn.close()
        return images
    
    def save_grading_result(self, session_id: str, image_id: str, grade: float, notes: str = ""):
        """Save person grading result"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Update training_images table
            cursor.execute('''
                UPDATE training_images 
                SET person_grade = ?, included_in_training = ?
                WHERE id = ? AND session_id = ?
            ''', (grade, grade >= 0.7, image_id, session_id))
            
            # Insert into person_grading_results
            cursor.execute('''
                INSERT INTO person_grading_results 
                (session_id, image_id, grade, grader_notes)
                VALUES (?, ?, ?, ?)
            ''', (session_id, image_id, grade, notes))
            
            conn.commit()
            logger.info(f"Saved grading for image {image_id}: {grade}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving grading: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def get_grading_stats(self, session_id: str) -> Dict:
        """Get grading statistics for a session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                COUNT(*) as total_images,
                COUNT(CASE WHEN person_grade IS NOT NULL THEN 1 END) as graded_images,
                COUNT(CASE WHEN person_grade >= 0.7 THEN 1 END) as approved_images,
                COUNT(CASE WHEN person_grade < 0.7 THEN 1 END) as rejected_images,
                AVG(person_grade) as avg_grade,
                AVG(ai_rating) as avg_ai_rating
            FROM training_images
            WHERE session_id = ?
        ''', (session_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        return {
            'total_images': row[0],
            'graded_images': row[1],
            'approved_images': row[2],
            'rejected_images': row[3],
            'average_grade': row[4] if row[4] else 0,
            'average_ai_rating': row[5] if row[5] else 0,
            'completion_percentage': (row[1] / row[0] * 100) if row[0] > 0 else 0
        }

# Initialize grading interface
grader = PersonGradingWebInterface()

@app.route('/')
def index():
    """Main grading interface"""
    return render_template('grader_index.html')

@app.route('/api/session/<session_id>/images')
def get_images(session_id):
    """Get images for grading"""
    try:
        images = grader.get_images_for_grading(session_id)
        return jsonify({
            'success': True,
            'images': images,
            'count': len(images)
        })
    except Exception as e:
        logger.error(f"Error getting images: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/session/<session_id>/grade', methods=['POST'])
def submit_grade(session_id):
    """Submit grading result"""
    try:
        data = request.json
        image_id = data.get('image_id')
        grade = float(data.get('grade', 0))
        notes = data.get('notes', '')
        
        if not image_id or grade < 0 or grade > 1:
            return jsonify({
                'success': False,
                'error': 'Invalid grade data'
            }), 400
        
        success = grader.save_grading_result(session_id, image_id, grade, notes)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Grade saved successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to save grade'
            }), 500
            
    except Exception as e:
        logger.error(f"Error saving grade: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/session/<session_id>/stats')
def get_stats(session_id):
    """Get grading statistics"""
    try:
        stats = grader.get_grading_stats(session_id)
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/session/<session_id>/complete', methods=['POST'])
def complete_session(session_id):
    """Mark grading session as complete"""
    try:
        # Update session status in database
        conn = sqlite3.connect(grader.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE training_sessions 
            SET status = 'grading_complete' 
            WHERE id = ?
        ''', (session_id,))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Session {session_id} marked as complete")
        
        return jsonify({
            'success': True,
            'message': 'Session completed successfully'
        })
        
    except Exception as e:
        logger.error(f"Error completing session: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/image/<path:image_path>')
def serve_image(image_path):
    """Serve image files"""
    try:
        # Security: ensure path is within allowed directory
        full_path = grader.image_base_path / image_path
        if not str(full_path).startswith(str(grader.image_base_path)):
            return "Access denied", 403
        
        if full_path.exists():
            return send_file(str(full_path))
        else:
            return "Image not found", 404
            
    except Exception as e:
        logger.error(f"Error serving image: {e}")
        return "Error serving image", 500

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'grader_ready': True
    })

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    templates_dir = Path("templates")
    templates_dir.mkdir(exist_ok=True)
    
    # Create the HTML template
    template_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Waifu LoRA Training - Person Grading</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { background: #2c3e50; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        .stats { background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .image-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; }
        .image-card { background: white; border-radius: 8px; padding: 15px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .image-preview { width: 100%; height: 200px; object-fit: cover; border-radius: 4px; margin-bottom: 10px; }
        .image-info { font-size: 12px; color: #666; margin-bottom: 10px; }
        .rating-controls { display: flex; gap: 10px; margin-bottom: 10px; }
        .grade-btn { padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
        .grade-high { background: #27ae60; color: white; }
        .grade-medium { background: #f39c12; color: white; }
        .grade-low { background: #e74c3c; color: white; }
        .grade-reject { background: #95a5a6; color: white; }
        .notes-input { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; margin-top: 10px; }
        .progress-bar { background: #ecf0f1; height: 20px; border-radius: 10px; overflow: hidden; }
        .progress-fill { background: #3498db; height: 100%; transition: width 0.3s ease; }
        .session-selector { margin-bottom: 20px; }
        .session-input { padding: 10px; border: 1px solid #ddd; border-radius: 4px; margin-right: 10px; }
        .load-btn { padding: 10px 20px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; }
        .loading { text-align: center; padding: 40px; color: #666; }
        .error { background: #e74c3c; color: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
        .success { background: #27ae60; color: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎨 Waifu LoRA Training - Person Grading</h1>
            <p>Human validation for AI-graded training images</p>
        </div>
        
        <div class="session-selector">
            <input type="text" id="sessionId" class="session-input" placeholder="Enter session ID">
            <button onclick="loadSession()" class="load-btn">Load Session</button>
        </div>
        
        <div id="stats" class="stats" style="display:none;">
            <h3>Grading Progress</h3>
            <div class="progress-bar">
                <div id="progressFill" class="progress-fill" style="width: 0%;"></div>
            </div>
            <p id="progressText">0% Complete</p>
            <div id="statsDetails"></div>
        </div>
        
        <div id="message"></div>
        <div id="loading" class="loading" style="display:none;">Loading images...</div>
        <div id="imageGrid" class="image-grid"></div>
    </div>

    <script>
        let currentSession = null;
        let images = [];
        let currentImageIndex = 0;

        function showMessage(message, type = 'info') {
            const messageDiv = document.getElementById('message');
            messageDiv.className = type;
            messageDiv.textContent = message;
            messageDiv.style.display = 'block';
            setTimeout(() => {
                messageDiv.style.display = 'none';
            }, 5000);
        }

        async function loadSession() {
            const sessionId = document.getElementById('sessionId').value.trim();
            if (!sessionId) {
                showMessage('Please enter a session ID', 'error');
                return;
            }

            currentSession = sessionId;
            document.getElementById('loading').style.display = 'block';
            document.getElementById('imageGrid').innerHTML = '';

            try {
                // Load images
                const imagesResponse = await fetch(`/api/session/${sessionId}/images`);
                const imagesData = await imagesResponse.json();
                
                if (!imagesData.success) {
                    throw new Error(imagesData.error);
                }

                images = imagesData.images;
                currentImageIndex = 0;

                // Load stats
                const statsResponse = await fetch(`/api/session/${sessionId}/stats`);
                const statsData = await statsResponse.json();
                
                if (statsData.success) {
                    updateStats(statsData.stats);
                }

                displayImages();
                showMessage(`Loaded ${images.length} images for grading`, 'success');
                
            } catch (error) {
                showMessage(`Error loading session: ${error.message}`, 'error');
            } finally {
                document.getElementById('loading').style.display = 'none';
            }
        }

        function updateStats(stats) {
            const progressFill = document.getElementById('progressFill');
            const progressText = document.getElementById('progressText');
            const statsDetails = document.getElementById('statsDetails');
            
            progressFill.style.width = stats.completion_percentage + '%';
            progressText.textContent = `${Math.round(stats.completion_percentage)}% Complete`;
            
            statsDetails.innerHTML = `
                <p>Total Images: ${stats.total_images}</p>
                <p>Graded: ${stats.graded_images} (${Math.round(stats.graded_images/stats.total_images*100)}%)</p>
                <p>Approved: ${stats.approved_images}</p>
                <p>Rejected: ${stats.rejected_images}</p>
                <p>Average Grade: ${stats.average_grade.toFixed(2)}</p>
                <p>Average AI Rating: ${stats.average_ai_rating.toFixed(2)}</p>
            `;
            
            document.getElementById('stats').style.display = 'block';
        }

        function displayImages() {
            const grid = document.getElementById('imageGrid');
            grid.innerHTML = '';

            images.forEach((image, index) => {
                const card = document.createElement('div');
                card.className = 'image-card';
                card.innerHTML = `
                    <img src="/image/${image.path}" alt="Training Image" class="image-preview" onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZGRkIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxNCIgZmlsbD0iIzk5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkltYWdlIG5vdCBmb3VuZDwvdGV4dD48L3N2Zz4='">
                    <div class="image-info">
                        <p><strong>AI Rating:</strong> ${image.ai_rating.toFixed(2)}</p>
                        <p><strong>Technical:</strong> ${image.technical_score.toFixed(2)}</p>
                        <p><strong>Aesthetic:</strong> ${image.aesthetic_score.toFixed(2)}</p>
                        <p><strong>Content:</strong> ${image.content_type}</p>
                    </div>
                    <div class="rating-controls">
                        <button class="grade-btn grade-high" onclick="submitGrade('${image.id}', 0.9, 'Excellent')">Excellent (0.9)</button>
                        <button class="grade-btn grade-medium" onclick="submitGrade('${image.id}', 0.7, 'Good')">Good (0.7)</button>
                        <button class="grade-btn grade-low" onclick="submitGrade('${image.id}', 0.5, 'Average')">Average (0.5)</button>
                        <button class="grade-btn grade-reject" onclick="submitGrade('${image.id}', 0.3, 'Poor')">Poor (0.3)</button>
                    </div>
                    <input type="text" class="notes-input" placeholder="Optional notes..." id="notes-${image.id}">
                `;
                grid.appendChild(card);
            });
        }

        async function submitGrade(imageId, grade, defaultNote) {
            const notes = document.getElementById(`notes-${imageId}`).value || defaultNote;
            
            try {
                const response = await fetch(`/api/session/${currentSession}/grade`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        image_id: imageId,
                        grade: grade,
                        notes: notes
                    })
                });

                const result = await response.json();
                
                if (result.success) {
                    // Remove graded image from display
                    const card = document.querySelector(`#notes-${imageId}`).closest('.image-card');
                    card.style.opacity = '0.5';
                    card.querySelector('.rating-controls').innerHTML = '<p style="color: #27ae60; font-weight: bold;">✓ Graded</p>';
                    
                    // Refresh stats
                    const statsResponse = await fetch(`/api/session/${currentSession}/stats`);
                    const statsData = await statsResponse.json();
                    if (statsData.success) {
                        updateStats(statsData.stats);
                    }
                    
                    showMessage('Grade saved successfully', 'success');
                } else {
                    showMessage(`Error: ${result.error}`, 'error');
                }
                
            } catch (error) {
                showMessage(`Error submitting grade: ${error.message}`, 'error');
            }
        }

        // Initialize on page load
        document.addEventListener('DOMContentLoaded', function() {
            // Check if session ID is in URL
            const urlParams = new URLSearchParams(window.location.search);
            const sessionId = urlParams.get('session');
            if (sessionId) {
                document.getElementById('sessionId').value = sessionId;
                loadSession();
            }
        });
    </script>
</body>
</html>'''
        
        # Write template file
        template_path = templates_dir / "grader_index.html"
        with open(template_path, 'w') as f:
            f.write(template_content)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)