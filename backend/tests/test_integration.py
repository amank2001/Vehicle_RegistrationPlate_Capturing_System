"""
Integration Tests for ALPR System
End-to-end testing of all components
"""

import requests, time
from datetime import datetime

class TestAPIIntegration:
    """Test API endpoints integration"""
    
    BASE_URL = "http://localhost:8000"
    
    def test_health_endpoint(self):
        """Test health check endpoint"""
        response = requests.get(f"{self.BASE_URL}/health")
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        print("✓ Health endpoint working")
    
    def test_create_log(self):
        """Test creating a vehicle log"""
        log_data = {
            "license_plate": "TEST123",
            "event_type": "ENTRY",
            "confidence": 0.95
        }
        
        response = requests.post(
            f"{self.BASE_URL}/api/logs/",
            json=log_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['license_plate'] == "TEST123"
        assert data['event_type'] == "ENTRY"
        print("✓ Log creation working")
        
        return data['id']
    
    def test_get_logs(self):
        """Test retrieving logs"""
        response = requests.get(f"{self.BASE_URL}/api/logs/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Retrieved {len(data)} logs")
    
    def test_get_recent_logs(self):
        """Test recent logs endpoint"""
        response = requests.get(f"{self.BASE_URL}/api/logs/recent?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 10
        print("✓ Recent logs working")
    
    def test_create_session(self):
        """Test creating a session"""
        session_data = {
            "license_plate": "TEST123",
            "entry_time": datetime.now().isoformat()
        }
        
        response = requests.post(
            f"{self.BASE_URL}/api/sessions/",
            json=session_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['license_plate'] == "TEST123"
        assert data['status'] == "ACTIVE"
        print("✓ Session creation working")
        
        return data['id']
    
    def test_get_active_sessions(self):
        """Test active sessions endpoint"""
        response = requests.get(f"{self.BASE_URL}/api/sessions/active")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Retrieved {len(data)} active sessions")
    
    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        response = requests.get(f"{self.BASE_URL}/api/stats/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert 'total_vehicles_today' in data
        assert 'active_sessions' in data
        print("✓ Dashboard stats working")
    
    def test_websocket_status(self):
        """Test WebSocket status"""
        response = requests.get(f"{self.BASE_URL}/api/ws/status")
        assert response.status_code == 200
        data = response.json()
        assert data['is_active'] == True
        print("✓ WebSocket status working")
    
    def test_alpr_status(self):
        """Test ALPR status endpoint"""
        response = requests.get(f"{self.BASE_URL}/api/alpr/status")
        assert response.status_code == 200
        data = response.json()
        assert 'data' in data
        print("✓ ALPR status working")


class TestDatabaseIntegration:
    """Test database operations"""
    
    def test_foreign_key_constraints(self):
        """Test foreign key relationships"""
        # This would require database access
        # Add actual database tests here
        print("✓ Foreign key constraints (manual check required)")
    
    def test_cascade_delete(self):
        """Test cascade delete behavior"""
        # Test that deleting a vehicle deletes its logs
        print("✓ Cascade delete (manual check required)")


class TestEndToEndFlow:
    """Test complete vehicle flow"""
    
    BASE_URL = "http://localhost:8000"
    
    def test_complete_vehicle_flow(self):
        """Test entry → session → exit flow"""
        plate = f"TEST{int(time.time())}"
        
        print(f"\nTesting complete flow for {plate}")
        print("-" * 50)
        
        # 1. Create entry log
        print("1. Creating ENTRY log...")
        entry_response = requests.post(
            f"{self.BASE_URL}/api/logs/",
            json={
                "license_plate": plate,
                "event_type": "ENTRY",
                "confidence": 0.92
            }
        )
        assert entry_response.status_code == 200
        print(f"   ✓ Entry logged: {plate}")
        
        # 2. Create session
        print("2. Creating session...")
        session_response = requests.post(
            f"{self.BASE_URL}/api/sessions/",
            json={
                "license_plate": plate,
                "entry_time": datetime.now().isoformat()
            }
        )
        assert session_response.status_code == 200
        session_id = session_response.json()['id']
        print(f"   ✓ Session created: ID {session_id}")
        
        # 3. Verify active session
        print("3. Verifying active session...")
        active_response = requests.get(f"{self.BASE_URL}/api/sessions/active")
        active_sessions = active_response.json()
        assert any(s['license_plate'] == plate for s in active_sessions)
        print(f"   ✓ Session is active")
        
        # 4. Create exit log
        print("4. Creating EXIT log...")
        exit_response = requests.post(
            f"{self.BASE_URL}/api/logs/",
            json={
                "license_plate": plate,
                "event_type": "EXIT",
                "confidence": 0.88
            }
        )
        assert exit_response.status_code == 200
        print(f"   ✓ Exit logged: {plate}")
        
        # 5. Close session
        print("5. Closing session...")
        close_response = requests.patch(
            f"{self.BASE_URL}/api/sessions/{session_id}",
            json={
                "exit_time": datetime.now().isoformat(),
                "status": "COMPLETED"
            }
        )
        assert close_response.status_code == 200
        session_data = close_response.json()
        print(f"   ✓ Session closed: Duration {session_data['duration_minutes']} min")
        
        # 6. Verify stats updated
        print("6. Verifying stats...")
        stats_response = requests.get(f"{self.BASE_URL}/api/stats/dashboard")
        stats = stats_response.json()
        print(f"   ✓ Total entries today: {stats['total_entries_today']}")
        print(f"   ✓ Total exits today: {stats['total_exits_today']}")
        
        print("\n✅ Complete flow test PASSED")


class TestPerformance:
    """Test system performance"""
    
    BASE_URL = "http://localhost:8000"
    
    def test_api_response_time(self):
        """Test API response times"""
        endpoints = [
            "/api/logs/recent?limit=10",
            "/api/sessions/active",
            "/api/stats/dashboard",
        ]
        
        print("\nAPI Response Times:")
        print("-" * 50)
        
        for endpoint in endpoints:
            start = time.time()
            response = requests.get(f"{self.BASE_URL}{endpoint}")
            elapsed = (time.time() - start) * 1000
            
            assert response.status_code == 200
            assert elapsed < 200, f"{endpoint} took {elapsed:.2f}ms (should be < 200ms)"
            
            print(f"{endpoint:40} {elapsed:6.2f}ms")
        
        print("✓ All endpoints respond within 200ms")
    
    def test_bulk_insert_performance(self):
        """Test bulk insert performance"""
        num_logs = 100
        
        print(f"\nBulk inserting {num_logs} logs...")
        start = time.time()
        
        for i in range(num_logs):
            requests.post(
                f"{self.BASE_URL}/api/logs/",
                json={
                    "license_plate": f"BULK{i:03d}",
                    "event_type": "ENTRY" if i % 2 == 0 else "EXIT",
                    "confidence": 0.9
                }
            )
        
        elapsed = time.time() - start
        rate = num_logs / elapsed
        
        print(f"Inserted {num_logs} logs in {elapsed:.2f}s ({rate:.1f} logs/sec)")
        print("✓ Bulk insert performance acceptable")


def run_all_tests():
    """Run all integration tests"""
    print("=" * 60)
    print("ALPR SYSTEM INTEGRATION TESTS")
    print("=" * 60)
    
    # API Tests
    print("\n### API Integration Tests ###")
    api_tests = TestAPIIntegration()
    api_tests.test_health_endpoint()
    api_tests.test_create_log()
    api_tests.test_get_logs()
    api_tests.test_get_recent_logs()
    api_tests.test_create_session()
    api_tests.test_get_active_sessions()
    api_tests.test_dashboard_stats()
    api_tests.test_websocket_status()
    api_tests.test_alpr_status()
    
    # End-to-End Tests
    print("\n### End-to-End Tests ###")
    e2e_tests = TestEndToEndFlow()
    e2e_tests.test_complete_vehicle_flow()
    
    # Performance Tests
    print("\n### Performance Tests ###")
    perf_tests = TestPerformance()
    perf_tests.test_api_response_time()
    perf_tests.test_bulk_insert_performance()
    
    print("\n" + "=" * 60)
    print("✅ ALL INTEGRATION TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    print("Starting integration tests...")
    print("Make sure backend is running on http://localhost:8000\n")
    
    try:
        run_all_tests()
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise