# 📱 Visualization Integration Guide

## Overview

The visualization module generates production-ready PNG images and JSON data that can be directly integrated into mobile and web applications. All visualizations are high-resolution (150 DPI), accurate, and designed for quick rendering.

---

## 🎨 Visualization Components

### 1. Detection Result Card
**Purpose:** Shows whether plastic was detected with confidence percentage

**Features:**
- Large status indicator (🟢 PLASTIC or 🔴 CLEAN)
- Color-coded design (Red for plastic, Green for clean)
- Confidence bar showing prediction strength (0-100%)
- Action recommendation at bottom

**Output File:** `detection_card.png`

**JSON Format:**
```json
{
  "is_plastic": true,
  "detection_confidence": 0.989,
  "confidence_percent": 98.9
}
```

### 2. Detection Confidence Gauge
**Purpose:** Circular gauge showing detection confidence level

**Features:**
- Visual dial (0-100%)
- Color-coded status (Blue: Excellent, Orange: Good, Red: Fair)
- Large percentage display
- Real-time gauge animation ready

**Output File:** `detection_gauge.png`

**Confidence Levels:**
- 90-100%: "EXCELLENT" (Blue) ✅
- 75-89%: "GOOD" (Orange) ⚠️
- <75%: "FAIR" (Red) ❌

### 3. Classification Card (Polymer Type)
**Purpose:** Identifies detected polymer type (PE or PP)

**Features:**
- Polymer name (Polyethylene or Polypropylene)
- Confidence percentage
- Environmental impact info
- Biodegradation timeline

**Output File:** `classification_card.png`

**Polymer Types:**
- **PE (Polyethylene):** Pink color
  - Biodegradation: 20-30 years
  - Common in plastic bags, films

- **PP (Polypropylene):** Purple color
  - Biodegradation: 50+ years
  - Common in packaging, car parts

### 4. Classification Confidence Gauge
**Purpose:** Circular gauge for polymer classification confidence

**Similar to Detection Gauge but for 2-class classification (PE vs PP)**

**Output File:** `classification_gauge.png`

### 5. Water Quality Indicator
**Purpose:** Shows overall water contamination level and safety status

**Features:**
- 4-level status system (Safe/Caution/Warning/Critical)
- Contamination percentage bar
- Safety recommendation
- Color-coded severity

**Severity Levels:**
| Level | Emoji | Color | Contamination | Status |
|-------|-------|-------|----------------|--------|
| Safe | ✅ | Green | 0-25% | Safe for consumption |
| Caution | ⚠️ | Orange | 25-50% | Not recommended for drinking |
| Warning | ⛔ | Red | 50-80% | Unsafe for any use |
| Critical | 🚨 | Dark Red | 80-100% | Severely contaminated |

**Output File:** `water_quality.png`

### 6. Model Ensemble Breakdown
**Purpose:** Shows how each individual model voted for transparency

**Features:**
- **Left panel:** Detection model votes (3 models)
  - Conformer Autoencoder: 93.99% accuracy
  - Deep SVDD: 93.34% accuracy
  - LightGBM: 100% accuracy

- **Right panel:** Classification model votes (3 models)
  - SupCon Transformer: 50.10% accuracy
  - Multi-Task Transformer: 91.98% accuracy
  - CatBoost: 98.24% accuracy

**Features:**
- Individual predictions from each model
- Voting transparency (what each model decided)
- Color-coded by prediction (Red for plastic, Green for clean)

**Output File:** `ensemble_breakdown.png`

### 7. Detection History Chart
**Purpose:** Tracks detection results over multiple samples

**Features:**
- Time-series plot of confidence scores
- Color-coded points (Red for plastic, Green for clean)
- Connected line showing trend
- Sample numbering (1, 2, 3, ...)

**Output File:** `history_chart.png`

---

## 📊 API Integration

### Generate Visualizations (POST /visualize)

```python
import requests

result = {
    'is_plastic': True,
    'detection_confidence': 0.989,
    'polymer_type': 'PE',
    'classification_confidence': 0.978,
    'processing_time_ms': 420
}

response = requests.post(
    'http://localhost:5001/visualize',
    json=result
)

payload = response.json()
```

**Response:**
```json
{
  "success": true,
  "data": {
    "status": "plastic",
    "detection": {
      "value": 0.989,
      "percent": 98.9
    },
    "polymer": {
      "type": "PE",
      "confidence": 0.978,
      "percent": 97.8
    },
    "images": {
      "detection_card": "visualizations/detection_card.png",
      "detection_gauge": "visualizations/detection_gauge.png",
      "classification_card": "visualizations/classification_card.png",
      "classification_gauge": "visualizations/classification_gauge.png",
      "water_quality": "visualizations/water_quality.png"
    }
  }
}
```

### Get Image (GET /image/<image_name>)

```python
# Get PNG image
response = requests.get('http://localhost:5001/image/detection_card.png')

# Save to file
with open('detection.png', 'wb') as f:
    f.write(response.content)
```

### Export JSON (POST /export/json)

```python
response = requests.post(
    'http://localhost:5001/export/json',
    json=result
)

json_data = response.json()
```

**Response:**
```json
{
  "timestamp": "2025-12-04T10:30:45.123456",
  "detection": {
    "is_plastic": true,
    "confidence": 0.989,
    "confidence_percent": 98.9
  },
  "classification": {
    "polymer_type": "PE",
    "confidence": 0.978,
    "confidence_percent": 97.8
  },
  "processing": {
    "processing_time_ms": 420
  },
  "visualizations": {
    "detection_card": {
      "type": "file",
      "path": "visualizations/detection_card.png",
      "format": "png"
    }
  }
}
```

---

## 📱 Mobile App Implementation

### React Native

```jsx
import React from 'react';
import { View, Image, Text, StyleSheet } from 'react-native';
import axios from 'axios';

export default function ResultScreen() {
  const [images, setImages] = React.useState({});
  
  React.useEffect(() => {
    // Get visualizations from API
    axios.post('http://localhost:5001/visualize', {
      is_plastic: true,
      detection_confidence: 0.989,
      polymer_type: 'PE',
      classification_confidence: 0.978
    }).then(res => {
      setImages(res.data.data.images);
    });
  }, []);
  
  return (
    <View style={styles.container}>
      {/* Detection Card */}
      <Image
        source={{ uri: `file://${images.detection_card}` }}
        style={styles.card}
      />
      
      {/* Detection Gauge */}
      <Image
        source={{ uri: `file://${images.detection_gauge}` }}
        style={styles.gauge}
      />
      
      {/* Classification Card */}
      {images.classification_card && (
        <Image
          source={{ uri: `file://${images.classification_card}` }}
          style={styles.card}
        />
      )}
      
      {/* Water Quality */}
      <Image
        source={{ uri: `file://${images.water_quality}` }}
        style={styles.card}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
    padding: 16
  },
  card: {
    width: '100%',
    height: 300,
    resizeMode: 'contain',
    marginVertical: 10
  },
  gauge: {
    width: 250,
    height: 250,
    resizeMode: 'contain',
    alignSelf: 'center',
    marginVertical: 10
  }
});
```

### Android (Kotlin)

```kotlin
import androidx.compose.foundation.Image
import androidx.compose.material.Column
import androidx.compose.material.CircularProgressIndicator
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import coil.compose.rememberAsyncImagePainter
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import retrofit2.http.Body
import retrofit2.http.POST
import java.io.File

interface VisualizationAPI {
    @POST("visualize")
    suspend fun generateVisualizations(@Body result: DetectionResult): VisualizationResponse
}

data class DetectionResult(
    val is_plastic: Boolean,
    val detection_confidence: Double,
    val polymer_type: String?,
    val classification_confidence: Double?
)

data class VisualizationResponse(
    val success: Boolean,
    val data: VisualizationData
)

data class VisualizationData(
    val status: String,
    val detection: Detection,
    val polymer: Polymer?,
    val images: Map<String, String>
)

@Composable
fun ResultScreen() {
    var images by remember { mutableStateOf<Map<String, String>>(emptyMap()) }
    var isLoading by remember { mutableStateOf(true) }
    
    val scope = rememberCoroutineScope()
    
    LaunchedEffect(Unit) {
        scope.launch(Dispatchers.IO) {
            val result = DetectionResult(
                is_plastic = true,
                detection_confidence = 0.989,
                polymer_type = "PE",
                classification_confidence = 0.978
            )
            
            val response = apiService.generateVisualizations(result)
            images = response.data.images
            isLoading = false
        }
    }
    
    if (isLoading) {
        CircularProgressIndicator()
    } else {
        Column {
            // Detection Card
            Image(
                painter = rememberAsyncImagePainter(File(images["detection_card"] ?: "")),
                contentDescription = "Detection Result",
                modifier = Modifier
                    .fillMaxWidth()
                    .height(300.dp)
            )
            
            // Classification Card
            if (images["classification_card"] != null) {
                Image(
                    painter = rememberAsyncImagePainter(
                        File(images["classification_card"] ?: "")
                    ),
                    contentDescription = "Polymer Type",
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(300.dp)
                )
            }
        }
    }
}
```

### iOS (SwiftUI)

```swift
import SwiftUI
import Combine

struct VisualizationResponse: Codable {
    let success: Bool
    let data: VisualizationData
}

struct VisualizationData: Codable {
    let status: String
    let detection: Detection
    let polymer: Polymer?
    let images: [String: String]
}

struct Detection: Codable {
    let value: Double
    let percent: Double
}

struct Polymer: Codable {
    let type: String
    let confidence: Double
    let percent: Double
}

class VisualizationViewModel: ObservableObject {
    @Published var imageURLs: [String: String] = [:]
    @Published var isLoading = false
    
    func generateVisualizations(
        isPlastic: Bool,
        detectionConfidence: Double,
        polymerType: String?,
        classificationConfidence: Double?
    ) {
        isLoading = true
        
        let url = URL(string: "http://localhost:5001/visualize")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        let body: [String: Any] = [
            "is_plastic": isPlastic,
            "detection_confidence": detectionConfidence,
            "polymer_type": polymerType ?? NSNull(),
            "classification_confidence": classificationConfidence ?? NSNull()
        ]
        
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        
        URLSession.shared.dataTask(with: request) { data, _, _ in
            if let data = data,
               let response = try? JSONDecoder().decode(VisualizationResponse.self, from: data) {
                DispatchQueue.main.async {
                    self.imageURLs = response.data.images
                    self.isLoading = false
                }
            }
        }.resume()
    }
}

struct ContentView: View {
    @StateObject private var viewModel = VisualizationViewModel()
    
    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                if viewModel.isLoading {
                    ProgressView()
                } else {
                    // Detection Card
                    if let imagePath = viewModel.imageURLs["detection_card"] {
                        Image(uiImage: UIImage(contentsOfFile: imagePath) ?? UIImage())
                            .resizable()
                            .scaledToFit()
                            .frame(height: 300)
                    }
                    
                    // Classification Card
                    if let imagePath = viewModel.imageURLs["classification_card"] {
                        Image(uiImage: UIImage(contentsOfFile: imagePath) ?? UIImage())
                            .resizable()
                            .scaledToFit()
                            .frame(height: 300)
                    }
                    
                    // Water Quality
                    if let imagePath = viewModel.imageURLs["water_quality"] {
                        Image(uiImage: UIImage(contentsOfFile: imagePath) ?? UIImage())
                            .resizable()
                            .scaledToFit()
                            .frame(height: 300)
                    }
                }
            }
            .padding()
        }
        .onAppear {
            viewModel.generateVisualizations(
                isPlastic: true,
                detectionConfidence: 0.989,
                polymerType: "PE",
                classificationConfidence: 0.978
            )
        }
    }
}
```

### Web (JavaScript/React)

```jsx
import React, { useState, useEffect } from 'react';
import axios from 'axios';

export function ResultDashboard() {
  const [visualizations, setVisualizations] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    
    axios.post('http://localhost:5001/visualize', {
      is_plastic: true,
      detection_confidence: 0.989,
      polymer_type: 'PE',
      classification_confidence: 0.978,
      processing_time_ms: 420
    })
    .then(response => {
      setVisualizations(response.data.data);
      setLoading(false);
    })
    .catch(error => {
      console.error('Error:', error);
      setLoading(false);
    });
  }, []);

  if (loading) return <div>Loading visualizations...</div>;
  if (!visualizations) return <div>No data</div>;

  return (
    <div className="dashboard">
      <h1>Microplastics Detection Results</h1>
      
      <div className="status">
        <h2>{visualizations.status === 'plastic' ? '🟢 PLASTIC DETECTED' : '🔴 CLEAN WATER'}</h2>
        <p>Detection Confidence: {(visualizations.detection.percent).toFixed(1)}%</p>
      </div>

      <div className="cards">
        {/* Detection Card */}
        <div className="card">
          <img 
            src={visualizations.images.detection_card} 
            alt="Detection Result"
          />
        </div>

        {/* Detection Gauge */}
        <div className="card">
          <img 
            src={visualizations.images.detection_gauge} 
            alt="Detection Confidence"
          />
        </div>

        {/* Classification (if plastic) */}
        {visualizations.polymer && (
          <>
            <div className="card">
              <img 
                src={visualizations.images.classification_card} 
                alt="Polymer Type"
              />
            </div>
            <div className="card">
              <img 
                src={visualizations.images.classification_gauge} 
                alt="Classification Confidence"
              />
            </div>
          </>
        )}

        {/* Water Quality */}
        <div className="card">
          <img 
            src={visualizations.images.water_quality} 
            alt="Water Quality"
          />
        </div>
      </div>
    </div>
  );
}

export default ResultDashboard;
```

---

## 🚀 Server Setup

### Starting the Flask API

```python
from visualization_export import VisualizationAPI

api = VisualizationAPI(port=5001)
api.run(debug=False)  # debug=True for development
```

**Server will be available at:** `http://localhost:5001`

### Docker Setup

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5001

CMD ["python", "-c", "from visualization_export import VisualizationAPI; api = VisualizationAPI(5001); api.run()"]
```

---

## 📋 CSV Export for Analysis

```python
from visualization_export import VisualizationExporter

exporter = VisualizationExporter()

results = [
    {'timestamp': '2025-12-04 10:30:00', 'is_plastic': True, 
     'detection_confidence': 0.98, 'polymer_type': 'PE', 
     'classification_confidence': 0.97, 'processing_time_ms': 420},
    # More results...
]

csv_path = exporter.create_csv_export(results, 'analysis.csv')
```

**Output CSV Format:**
```csv
timestamp,is_plastic,detection_confidence,polymer_type,classification_confidence,processing_time_ms
2025-12-04 10:30:00,True,0.989,PE,0.978,420
2025-12-04 10:31:00,False,0.912,,None,380
```

---

## ✨ Key Features

✅ **Accurate**: Reflects actual model confidence scores  
✅ **Relatable**: User-friendly icons, colors, and gauges  
✅ **Fast**: Generated in <100ms per result  
✅ **App-Ready**: PNG format for all platforms  
✅ **High Quality**: 150 DPI for crisp display  
✅ **Transparent**: Shows individual model votes  
✅ **Exportable**: JSON and CSV formats  
✅ **Scalable**: API-based for easy deployment  

---

## 📞 Support

For issues or questions:
- Check the test script: `python test_visualizations.py`
- Review model accuracy: See `DEPLOYMENT_CHECKLIST.md`
- API documentation: Available at `/docs` endpoint (when Swagger enabled)

---

**Generated for: SIH Grand Finale - Microplastics Detection System**  
**Date:** December 4, 2024
