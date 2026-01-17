**************************ARCHITECTURE 1 CAMERA**************************************


┌─────────────────────────────────────────────────────────────┐
│                     Video Stream                             │
│              (RTSP/HTTP/Local Camera)                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              VideoStreamHandler                              │
│        • Connects to camera                                  │
│        • Extracts frames                                     │
│        • Auto-reconnect                                      │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              VehicleDetector (YOLO)                          │
│        • Detects vehicles in frame                           │
│        • Returns bounding boxes                              │
│        • Zone-based filtering                                │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              DirectionDetector                               │
│        • Tracks vehicle positions                            │
│        • Determines ENTRY/EXIT                               │
│        • Cooldown management                                 │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              OCREngine (EasyOCR)                             │
│        • Detects license plate region                        │
│        • Preprocesses image                                  │
│        • Recognizes text                                     │
│        • Validates result                                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              ALPRProcessor                                   │
│        • Orchestrates all components                         │
│        • Saves detection images                              │
│        • Triggers callbacks                                  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              ServiceManager                                  │
│        • Database operations                                 │
│        • Session management                                  │
│        • WebSocket events (Phase 2)                          │
└─────────────────────────────────────────────────────────────┘


********************************ARCHITECTURE 2 ALPR ENGINE**********************************

┌─────────────────────────────────────────────────────────────┐
│                    ALPR Processor                            │
│              (Detects vehicles)                              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              ServiceManager                                  │
│        • Saves to database                                   │
│        • Calls emit_detection_event()                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              WebSocketManager                                │
│        • emit_detection()                                    │
│        • Broadcasts to subscribed clients                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Socket.IO Server                                │
│        • Sends event via WebSocket                           │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Frontend (Browser)                              │
│        • useWebSocket hook receives event                    │
│        • Updates React state                                 │
│        • UI re-renders automatically                         │
└─────────────────────────────────────────────────────────────┘