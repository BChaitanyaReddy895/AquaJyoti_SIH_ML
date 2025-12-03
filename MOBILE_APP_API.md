# Mobile App Communication - JSON API Reference

## 📡 Data Format from Raspberry Pi to Mobile App

---

## JSON Response Structure

```json
{
  "timestamp": "2025-11-23 10:30:45",
  "is_plastic": true,
  "detection_confidence": 0.989,
  "polymer_type": "PE",
  "classification_confidence": 0.978,
  "processing_time_ms": 450
}
```

---

## Field Descriptions

| Field | Type | Description | Possible Values |
|-------|------|-------------|-----------------|
| `timestamp` | string | Date and time of analysis | ISO format: "YYYY-MM-DD HH:MM:SS" |
| `is_plastic` | boolean | Whether plastic was detected | `true` or `false` |
| `detection_confidence` | float | Confidence of detection (0-1) | 0.0 to 1.0 (higher = more confident) |
| `polymer_type` | string | Type of plastic detected | `"PE"`, `"PP"`, or `"Non-plastic"` |
| `classification_confidence` | float or null | Confidence of classification (0-1) | 0.0 to 1.0, or `null` if no plastic |
| `processing_time_ms` | integer | Processing time in milliseconds | 300-500 typically |

---

## Example Responses

### Example 1: Plastic Detected (PE)
```json
{
  "timestamp": "2025-11-23 14:25:10",
  "is_plastic": true,
  "detection_confidence": 0.996,
  "polymer_type": "PE",
  "classification_confidence": 0.982,
  "processing_time_ms": 420
}
```

**Display in App:**
```
🟢 PLASTIC DETECTED
Type: Polyethylene (PE)
Detection: 99.6% confident
Classification: 98.2% confident
Analysis completed in 420ms
```

---

### Example 2: Plastic Detected (PP)
```json
{
  "timestamp": "2025-11-23 14:26:33",
  "is_plastic": true,
  "detection_confidence": 0.975,
  "polymer_type": "PP",
  "classification_confidence": 0.968,
  "processing_time_ms": 385
}
```

**Display in App:**
```
🟢 PLASTIC DETECTED
Type: Polypropylene (PP)
Detection: 97.5% confident
Classification: 96.8% confident
Analysis completed in 385ms
```

---

### Example 3: No Plastic Detected
```json
{
  "timestamp": "2025-11-23 14:27:52",
  "is_plastic": false,
  "detection_confidence": 0.912,
  "polymer_type": "Non-plastic",
  "classification_confidence": null,
  "processing_time_ms": 340
}
```

**Display in App:**
```
🔴 NO PLASTIC DETECTED
Water sample is clean
Detection: 91.2% confident
Analysis completed in 340ms
```

---

## WiFi Connection Code (Mobile App Side)

### Python Example (for testing)
```python
import socket
import json

# Connect to Raspberry Pi
PI_IP = "192.168.1.100"  # Replace with your Pi's IP
PI_PORT = 5000

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect((PI_IP, PI_PORT))

# Request analysis (optional handshake)
sock.send(b"ANALYZE")

# Receive result
data = sock.recv(4096).decode('utf-8')
result = json.loads(data)

# Use the result
if result['is_plastic']:
    print(f"⚠️ PLASTIC DETECTED: {result['polymer_type']}")
    print(f"   Confidence: {result['classification_confidence']:.1%}")
else:
    print("✅ Water is clean (no plastic)")

sock.close()
```

---

### Android (Java/Kotlin) Example
```java
// Add to build.gradle
// implementation 'com.google.code.gson:gson:2.8.9'

import java.net.Socket;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import com.google.gson.Gson;

class MicroplasticResult {
    String timestamp;
    boolean is_plastic;
    double detection_confidence;
    String polymer_type;
    Double classification_confidence;
    int processing_time_ms;
}

// In your Activity/Fragment
new Thread(() -> {
    try {
        Socket socket = new Socket("192.168.1.100", 5000);
        
        // Read response
        BufferedReader reader = new BufferedReader(
            new InputStreamReader(socket.getInputStream())
        );
        String json = reader.readLine();
        
        // Parse JSON
        Gson gson = new Gson();
        MicroplasticResult result = gson.fromJson(json, MicroplasticResult.class);
        
        // Update UI on main thread
        runOnUiThread(() -> {
            if (result.is_plastic) {
                statusText.setText("🟢 PLASTIC DETECTED");
                typeText.setText("Type: " + result.polymer_type);
                confidenceText.setText(
                    String.format("Confidence: %.1f%%", 
                    result.classification_confidence * 100)
                );
            } else {
                statusText.setText("🔴 NO PLASTIC");
                typeText.setText("Water is clean");
            }
        });
        
        socket.close();
    } catch (Exception e) {
        e.printStackTrace();
    }
}).start();
```

---

### iOS (Swift) Example
```swift
import Foundation

struct MicroplasticResult: Codable {
    let timestamp: String
    let is_plastic: Bool
    let detection_confidence: Double
    let polymer_type: String
    let classification_confidence: Double?
    let processing_time_ms: Int
}

class RaspberryPiClient {
    func analyzeWater() {
        let host = "192.168.1.100"
        let port: UInt16 = 5000
        
        var readStream: Unmanaged<CFReadStream>?
        var writeStream: Unmanaged<CFWriteStream>?
        
        CFStreamCreatePairWithSocketToHost(
            kCFAllocatorDefault,
            host as CFString,
            port,
            &readStream,
            &writeStream
        )
        
        let inputStream = readStream!.takeRetainedValue() as InputStream
        inputStream.open()
        
        // Read JSON response
        var buffer = [UInt8](repeating: 0, count: 4096)
        let bytesRead = inputStream.read(&buffer, maxLength: buffer.count)
        
        if bytesRead > 0 {
            let data = Data(bytes: buffer, count: bytesRead)
            let decoder = JSONDecoder()
            
            if let result = try? decoder.decode(MicroplasticResult.self, from: data) {
                DispatchQueue.main.async {
                    if result.is_plastic {
                        self.statusLabel.text = "🟢 PLASTIC DETECTED"
                        self.typeLabel.text = "Type: \(result.polymer_type)"
                        self.confidenceLabel.text = 
                            String(format: "Confidence: %.1f%%", 
                                   result.classification_confidence! * 100)
                    } else {
                        self.statusLabel.text = "🔴 NO PLASTIC"
                        self.typeLabel.text = "Water is clean"
                    }
                }
            }
        }
        
        inputStream.close()
    }
}
```

---

### React Native (JavaScript) Example
```javascript
import React, { useState } from 'react';
import { View, Text, Button } from 'react-native';

const MicroplasticsApp = () => {
  const [result, setResult] = useState(null);
  
  const analyzeWater = async () => {
    try {
      const PI_IP = '192.168.1.100';
      const PI_PORT = 5000;
      
      // Connect to Raspberry Pi
      const response = await fetch(`http://${PI_IP}:${PI_PORT}/analyze`);
      const data = await response.json();
      
      setResult(data);
    } catch (error) {
      console.error('Connection error:', error);
    }
  };
  
  return (
    <View>
      <Button title="Analyze Water Sample" onPress={analyzeWater} />
      
      {result && (
        <View>
          <Text style={{ fontSize: 24, fontWeight: 'bold' }}>
            {result.is_plastic ? '🟢 PLASTIC DETECTED' : '🔴 NO PLASTIC'}
          </Text>
          
          {result.is_plastic && (
            <>
              <Text>Type: {result.polymer_type}</Text>
              <Text>
                Confidence: {(result.classification_confidence * 100).toFixed(1)}%
              </Text>
            </>
          )}
          
          <Text>Processing: {result.processing_time_ms}ms</Text>
        </View>
      )}
    </View>
  );
};

export default MicroplasticsApp;
```

---

## Bluetooth Communication (Alternative)

### Python Example
```python
import bluetooth
import json

# Scan for Raspberry Pi
devices = bluetooth.discover_devices(lookup_names=True)
pi_address = None

for addr, name in devices:
    if "raspberrypi" in name.lower():
        pi_address = addr
        break

if pi_address:
    # Connect
    sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
    sock.connect((pi_address, 1))
    
    # Receive data
    data = sock.recv(4096).decode('utf-8')
    result = json.loads(data)
    
    print(f"Plastic: {result['is_plastic']}")
    print(f"Type: {result['polymer_type']}")
    
    sock.close()
```

---

## Error Handling

### Connection Errors
```python
import socket
import json

def analyze_sample():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)  # 10 second timeout
        sock.connect(("192.168.1.100", 5000))
        
        data = sock.recv(4096).decode('utf-8')
        result = json.loads(data)
        return result
        
    except socket.timeout:
        return {"error": "Connection timeout - Pi not responding"}
    except ConnectionRefusedError:
        return {"error": "Connection refused - Pi not running"}
    except json.JSONDecodeError:
        return {"error": "Invalid data received from Pi"}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}
    finally:
        sock.close()
```

---

## UI Design Recommendations

### Detection Screen Layout
```
┌─────────────────────────────────┐
│  Microplastics Detector         │
│                                 │
│  [ANALYZE WATER SAMPLE]         │
│                                 │
│  Status: 🟢 PLASTIC DETECTED    │
│                                 │
│  ┌─────────────────────────┐   │
│  │ Type: Polyethylene (PE) │   │
│  │                         │   │
│  │ Detection: 99.6% ████████│   │
│  │ Classification: 98.2% ██████│
│  │                         │   │
│  │ Time: 420ms             │   │
│  └─────────────────────────┘   │
│                                 │
│  History: [View]                │
└─────────────────────────────────┘
```

### Color Coding
- **🟢 Green:** Plastic detected (warning)
- **🔴 Red:** No plastic (safe)
- **🟡 Yellow:** Low confidence (<80%)

### Confidence Thresholds
- **>95%:** Excellent - Very confident
- **90-95%:** Good - Confident
- **80-90%:** Fair - Moderately confident
- **<80%:** Low - Retest recommended

---

## Testing Without Raspberry Pi

Use this mock server for app development:

```python
# mock_server.py - Run on your PC for testing
import socket
import json
import time
import random

def mock_pi_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(('0.0.0.0', 5000))
    sock.listen(1)
    
    print("Mock Raspberry Pi server running on port 5000")
    
    while True:
        conn, addr = sock.accept()
        print(f"Connection from {addr}")
        
        # Simulate random result
        result = {
            "timestamp": time.strftime('%Y-%m-%d %H:%M:%S'),
            "is_plastic": random.choice([True, True, False]),  # 66% plastic
            "detection_confidence": random.uniform(0.85, 0.99),
            "polymer_type": random.choice(["PE", "PP", "Non-plastic"]),
            "classification_confidence": random.uniform(0.90, 0.98) if random.random() > 0.3 else None,
            "processing_time_ms": random.randint(300, 500)
        }
        
        # Send JSON
        conn.send(json.dumps(result).encode('utf-8'))
        conn.close()

if __name__ == "__main__":
    mock_pi_server()
```

Run this on your PC, then connect your app to `localhost:5000` for testing!

---

**Your mobile app is now ready to receive and display microplastics detection results!** 📱✅
