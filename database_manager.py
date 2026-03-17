"""
SQLite Database Schema for AquaJyoti System
Handles offline storage on Raspberry Pi and mobile app
Used for test results, history, and synchronization

Tables:
- tests: Main test results
- samples: Sample metadata
- locations: GPS locations
- sync_queue: Pending uploads to server
- calibration: Reference calibration data
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AquaJyotiDatabase:
    """
    SQLite database manager for AquaJyoti
    Supports offline-first architecture
    """
    
    def __init__(self, db_path: str = 'aquajyoti.db'):
        """
        Initialize database
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.connection = None
        self._initialize_database()
    
    def connect(self):
        """Create database connection"""
        try:
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row
            logger.info(f"✓ Connected to database: {self.db_path}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to database: {e}")
            raise
    
    def _initialize_database(self):
        """Create tables if they don't exist"""
        self.connect()
        cursor = self.connection.cursor()
        
        try:
            # Table 1: Tests (main results)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tests (
                    test_id TEXT PRIMARY KEY,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    sample_id TEXT,
                    location_id TEXT,
                    
                    -- Detection Results
                    plastic_detected BOOLEAN,
                    detection_confidence REAL,
                    
                    -- Classification Results
                    primary_plastic_type TEXT,
                    classification_confidence REAL,
                    plastic_types_json TEXT,
                    
                    -- Concentration
                    concentration_percent REAL,
                    concentration_mg_per_ml REAL,
                    concentration_mg_in_sample REAL,
                    concentration_mg_total_solution REAL,
                    
                    -- Metadata
                    processing_time_ms INTEGER,
                    health_status TEXT,
                    risk_level TEXT,
                    notes TEXT,
                    
                    -- Sync Status
                    synced BOOLEAN DEFAULT 0,
                    synced_timestamp DATETIME,
                    
                    FOREIGN KEY (sample_id) REFERENCES samples(sample_id),
                    FOREIGN KEY (location_id) REFERENCES locations(location_id)
                )
            ''')
            
            # Table 2: Samples (sample metadata)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS samples (
                    sample_id TEXT PRIMARY KEY,
                    created_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Sample Info
                    sample_type TEXT,
                    volume_ml REAL,
                    collection_date DATETIME,
                    
                    -- Dye & Staining
                    dye_type TEXT,
                    dye_volume_ml REAL,
                    mixing_time_s REAL,
                    
                    -- Notes
                    description TEXT,
                    notes TEXT
                )
            ''')
            
            # Table 3: Locations (GPS data)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS locations (
                    location_id TEXT PRIMARY KEY,
                    created_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Coordinates
                    latitude REAL,
                    longitude REAL,
                    altitude_m REAL,
                    accuracy_m REAL,
                    
                    -- Location Info
                    location_name TEXT,
                    address TEXT,
                    water_body TEXT,
                    
                    -- Notes
                    notes TEXT
                )
            ''')
            
            # Table 4: Sync Queue (offline-first sync)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sync_queue (
                    sync_id TEXT PRIMARY KEY,
                    created_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Sync Info
                    test_id TEXT,
                    entity_type TEXT,
                    operation TEXT,
                    payload_json TEXT,
                    
                    -- Status
                    status TEXT DEFAULT 'pending',
                    retry_count INTEGER DEFAULT 0,
                    last_retry DATETIME,
                    
                    FOREIGN KEY (test_id) REFERENCES tests(test_id)
                )
            ''')
            
            # Table 5: Calibration Data
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS calibration (
                    calibration_id TEXT PRIMARY KEY,
                    created_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Reference Data
                    plastic_type TEXT,
                    reference_intensity REAL,
                    reference_variance REAL,
                    reference_samples INTEGER,
                    
                    -- Calibration Status
                    is_active BOOLEAN DEFAULT 0,
                    calibration_date DATETIME,
                    calibration_status TEXT,
                    
                    -- Notes
                    notes TEXT
                )
            ''')
            
            # Table 6: ML Model Versions
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS model_versions (
                    model_id TEXT PRIMARY KEY,
                    created_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Model Info
                    model_name TEXT,
                    model_type TEXT,
                    version TEXT,
                    
                    -- Performance
                    accuracy REAL,
                    precision REAL,
                    recall REAL,
                    f1_score REAL,
                    
                    -- Status
                    is_active BOOLEAN DEFAULT 0,
                    deployment_date DATETIME,
                    
                    -- Metadata
                    training_samples INTEGER,
                    framework TEXT,
                    notes TEXT
                )
            ''')
            
            # Table 7: User Feedback (for crowdsourcing validation)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_feedback (
                    feedback_id TEXT PRIMARY KEY,
                    created_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Test Reference
                    test_id TEXT,
                    user_id TEXT,
                    
                    -- Feedback
                    result_correct BOOLEAN,
                    actual_plastic_type TEXT,
                    confidence_score INTEGER,
                    
                    -- Notes
                    notes TEXT,
                    
                    FOREIGN KEY (test_id) REFERENCES tests(test_id)
                )
            ''')
            
            self.connection.commit()
            logger.info("✓ Database tables created/verified")
        
        except Exception as e:
            logger.error(f"❌ Failed to initialize database: {e}")
            raise
    
    # ========================================================================
    # TEST OPERATIONS
    # ========================================================================
    
    def insert_test(self, test_data: Dict) -> str:
        """
        Insert test result into database
        
        Args:
            test_data: Dictionary with test results
        
        Returns:
            test_id
        """
        cursor = self.connection.cursor()
        
        test_id = test_data.get('test_id')
        
        cursor.execute('''
            INSERT INTO tests (
                test_id, sample_id, location_id,
                plastic_detected, detection_confidence,
                primary_plastic_type, classification_confidence, plastic_types_json,
                concentration_percent, concentration_mg_per_ml,
                concentration_mg_in_sample, concentration_mg_total_solution,
                processing_time_ms, health_status, risk_level, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            test_id,
            test_data.get('sample_id'),
            test_data.get('location_id'),
            test_data.get('plastic_detected'),
            test_data.get('detection_confidence'),
            test_data.get('primary_plastic_type'),
            test_data.get('classification_confidence'),
            json.dumps(test_data.get('plastic_types', [])),
            test_data.get('concentration_percent'),
            test_data.get('concentration_mg_per_ml'),
            test_data.get('concentration_mg_in_sample'),
            test_data.get('concentration_mg_total_solution'),
            test_data.get('processing_time_ms'),
            test_data.get('health_status'),
            test_data.get('risk_level'),
            test_data.get('notes', '')
        ))
        
        self.connection.commit()
        logger.info(f"✓ Test inserted: {test_id}")
        return test_id
    
    def get_test(self, test_id: str) -> Optional[Dict]:
        """Get test result by ID"""
        cursor = self.connection.cursor()
        cursor.execute('SELECT * FROM tests WHERE test_id = ?', (test_id,))
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
    
    def get_all_tests(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        """Get all tests with pagination"""
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT * FROM tests
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        ''', (limit, offset))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def get_unsync_tests(self) -> List[Dict]:
        """Get tests that haven't been synced to server"""
        cursor = self.connection.cursor()
        cursor.execute('SELECT * FROM tests WHERE synced = 0')
        return [dict(row) for row in cursor.fetchall()]
    
    def mark_test_synced(self, test_id: str):
        """Mark test as synced to server"""
        cursor = self.connection.cursor()
        cursor.execute('''
            UPDATE tests
            SET synced = 1, synced_timestamp = CURRENT_TIMESTAMP
            WHERE test_id = ?
        ''', (test_id,))
        self.connection.commit()
        logger.info(f"✓ Test marked as synced: {test_id}")
    
    def delete_test(self, test_id: str):
        """Delete test (for local cleanup)"""
        cursor = self.connection.cursor()
        cursor.execute('DELETE FROM tests WHERE test_id = ?', (test_id,))
        self.connection.commit()
        logger.info(f"✓ Test deleted: {test_id}")
    
    # ========================================================================
    # LOCATION OPERATIONS
    # ========================================================================
    
    def insert_location(self, location_data: Dict) -> str:
        """Insert GPS location"""
        cursor = self.connection.cursor()
        location_id = location_data.get('location_id')
        
        cursor.execute('''
            INSERT INTO locations (
                location_id, latitude, longitude, altitude_m, accuracy_m,
                location_name, address, water_body, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            location_id,
            location_data.get('latitude'),
            location_data.get('longitude'),
            location_data.get('altitude_m'),
            location_data.get('accuracy_m'),
            location_data.get('location_name'),
            location_data.get('address'),
            location_data.get('water_body'),
            location_data.get('notes', '')
        ))
        
        self.connection.commit()
        logger.info(f"✓ Location inserted: {location_id}")
        return location_id
    
    def get_locations(self, limit: int = 50) -> List[Dict]:
        """Get all locations"""
        cursor = self.connection.cursor()
        cursor.execute('SELECT * FROM locations ORDER BY created_timestamp DESC LIMIT ?', (limit,))
        return [dict(row) for row in cursor.fetchall()]
    
    # ========================================================================
    # SYNC OPERATIONS
    # ========================================================================
    
    def add_to_sync_queue(self, test_id: str, payload: Dict):
        """Add item to sync queue"""
        import uuid
        cursor = self.connection.cursor()
        sync_id = str(uuid.uuid4())
        
        cursor.execute('''
            INSERT INTO sync_queue (
                sync_id, test_id, entity_type, operation, payload_json, status
            )
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            sync_id,
            test_id,
            'test',
            'upload',
            json.dumps(payload),
            'pending'
        ))
        
        self.connection.commit()
        logger.info(f"✓ Added to sync queue: {sync_id}")
        return sync_id
    
    def get_pending_syncs(self) -> List[Dict]:
        """Get items pending sync"""
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT * FROM sync_queue
            WHERE status = 'pending'
            ORDER BY created_timestamp ASC
            LIMIT 100
        ''')
        return [dict(row) for row in cursor.fetchall()]
    
    def mark_sync_complete(self, sync_id: str):
        """Mark sync as complete"""
        cursor = self.connection.cursor()
        cursor.execute('''
            UPDATE sync_queue
            SET status = 'complete'
            WHERE sync_id = ?
        ''', (sync_id,))
        self.connection.commit()
    
    # ========================================================================
    # STATISTICS
    # ========================================================================
    
    def get_statistics(self) -> Dict:
        """Get database statistics"""
        cursor = self.connection.cursor()
        
        cursor.execute('SELECT COUNT(*) as count FROM tests')
        total_tests = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM tests WHERE plastic_detected = 1')
        plastic_tests = cursor.fetchone()['count']
        
        cursor.execute('SELECT AVG(detection_confidence) as avg_conf FROM tests')
        avg_confidence = cursor.fetchone()['avg_conf']
        
        cursor.execute('SELECT AVG(concentration_percent) as avg_conc FROM tests WHERE concentration_percent > 0')
        avg_concentration = cursor.fetchone()['avg_conc']
        
        cursor.execute('SELECT COUNT(*) as count FROM sync_queue WHERE status = "pending"')
        pending_syncs = cursor.fetchone()['count']
        
        return {
            'total_tests': total_tests,
            'tests_with_plastic': plastic_tests,
            'avg_detection_confidence': avg_confidence,
            'avg_concentration': avg_concentration,
            'pending_syncs': pending_syncs,
            'database_file': self.db_path
        }
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            logger.info("✓ Database closed")


# ============================================================================
# DATABASE INITIALIZATION EXAMPLE
# ============================================================================

if __name__ == '__main__':
    # Initialize database
    db = AquaJyotiDatabase('aquajyoti.db')
    
    logger.info("\n" + "="*70)
    logger.info("AquaJyoti Database Initialized")
    logger.info("="*70)
    
    # Example: Insert a test
    example_test = {
        'test_id': f'test_{datetime.now().strftime("%Y%m%d_%H%M%S")}',
        'sample_id': 'sample_001',
        'location_id': 'loc_001',
        'plastic_detected': True,
        'detection_confidence': 0.92,
        'primary_plastic_type': 'PE',
        'classification_confidence': 0.87,
        'plastic_types': [
            {'type': 'PE', 'prob': 0.45},
            {'type': 'PP', 'prob': 0.30}
        ],
        'concentration_percent': 17.9,
        'concentration_mg_per_ml': 1.79,
        'concentration_mg_in_sample': 20.9,
        'concentration_mg_total_solution': 38.4,
        'processing_time_ms': 456,
        'health_status': 'CAUTION',
        'risk_level': 'medium'
    }
    
    # Insert test
    test_id = db.insert_test(example_test)
    
    # Retrieve test
    retrieved = db.get_test(test_id)
    logger.info(f"\n✓ Retrieved test: {retrieved['test_id']}")
    
    # Get statistics
    stats = db.get_statistics()
    logger.info(f"\n📊 Database Statistics:")
    for key, value in stats.items():
        logger.info(f"   {key}: {value}")
    
    db.close()
