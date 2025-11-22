# POD Image Specifications - Quick Reference

## 🎯 EXACT SPECS FOR TOP 3 PROVIDERS

### **T-SHIRTS**
- **Printify**: `4500×5400px @ 300 DPI` (15"×18")
- **Printful**: `3600×4800px @ 300 DPI` (12"×16") 
- **Gelato**: `4500×5400px @ 300 DPI` (15"×18")

### **MUGS**
- **Printify**: `2700×1200px @ 300 DPI` (9"×4")
- **Printful**: `2400×1200px @ 300 DPI` (8"×4")
- **Gelato**: `2700×1200px @ 300 DPI` (9"×4")

### **POSTERS**
- **Printify**: `6000×9000px @ 300 DPI` (20"×30")
- **Printful**: `6000×9000px @ 300 DPI` (20"×30")
- **Gelato**: `6000×9000px @ 300 DPI` (20"×30")

### **HOODIES**
- **Printify**: `4800×6000px @ 300 DPI` (16"×20")
- **Printful**: `4200×5400px @ 300 DPI` (14"×18")
- **Gelato**: `4800×6000px @ 300 DPI` (16"×20")

### **TOTE BAGS**
- **Printify**: `3600×3600px @ 300 DPI` (12"×12")
- **Printful**: `3300×3300px @ 300 DPI` (11"×11")
- **Gelato**: `3600×3600px @ 300 DPI` (12"×12")

### **PHONE CASES**
- **Printify**: `1800×3600px @ 300 DPI` (6"×12")
- **Printful**: `1800×3600px @ 300 DPI` (6"×12")
- **Gelato**: `1800×3600px @ 300 DPI` (6"×12")

### **STICKERS**
- **Printify**: `1500×1500px @ 300 DPI` (5"×5")
- **Printful**: `1500×1500px @ 300 DPI` (5"×5")

### **PILLOWS**
- **Printify**: `4500×4500px @ 300 DPI` (15"×15")
- **Printful**: `4200×4200px @ 300 DPI` (14"×14")

---

## 📋 TECHNICAL REQUIREMENTS

### **DPI Standards**
- **Minimum**: 150 DPI (acceptable quality)
- **Recommended**: 300 DPI (professional quality)
- **Maximum**: 600 DPI (overkill for most products)

### **File Formats**
- **PNG**: Best for graphics, transparency, sharp edges
- **JPEG**: Best for photos, smaller file sizes
- **File Size Limits**:
  - Printify: 100MB max
  - Printful: 50MB max  
  - Gelato: 25MB max

### **Color Mode**
- **RGB**: All providers accept RGB
- **CMYK**: Not required, providers convert automatically

### **Bleed & Safe Zones**
- **Printify**: 0.5" bleed, 1" safe zone
- **Printful**: 0.25" bleed, 0.5" safe zone
- **Gelato**: No bleed requirements

---

## ⚡ GPU/CPU OPTIMIZATION STRATEGY

### **For Your GPU Workers**
```bash
# Generate at base resolution first (faster)
SDXL_BASE_SIZE: 1024x1024

# Then upscale to POD specs (batch processing)
UPSCALE_TARGET: 4500x5400 for tshirts
```

### **Batch Processing Workflow**
1. **Generate**: 1024×1024 base images (fast)
2. **Upscale**: Use AI upscaler to POD specs (batch)
3. **Optimize**: Resize for each provider (automated)
4. **Upload**: Provider-specific formats

### **Memory Management**
- **4500×5400px image**: ~70MB uncompressed
- **6000×9000px image**: ~160MB uncompressed
- **Batch size**: Process 5-10 images at a time

---

## 🚀 IMPLEMENTATION NOTES

### **System Handles This Automatically**
Your POD system now:
- ✅ Generates base artwork with SDXL
- ✅ Optimizes for each provider's exact specs
- ✅ Validates file sizes and formats
- ✅ Uploads provider-specific versions

### **What You Need to Do**
1. **Generate art**: Use 1024×1024 base resolution
2. **System optimizes**: Automatic resize to exact specs
3. **Upload happens**: Provider-specific formats

### **Quick Test**
```bash
# Test t-shirt optimization
python pod_image_optimizer.py --product tshirt --provider printify
# Result: 4500×5400px @ 300 DPI, PNG format, <100MB
```

---

## 💡 PRO TIPS

### **File Size Management**
- Use PNG for graphics, JPEG for photos
- Compress PNGs without quality loss
- Monitor upload times vs. file sizes

### **Quality Control**
- Always test with sample orders
- Check print quality on different products
- Monitor customer feedback

### **Scaling Strategy**
- Start with t-shirts (highest margin)
- Add products based on performance
- Optimize based on sales data