"""
Database Query Optimization
Optimized queries for common operations with caching
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from functools import lru_cache
import time

from app.models.vehicle import Vehicle, VehicleLog, VehicleSession


class QueryOptimizer:
    """Optimized database queries with caching"""
    
    @staticmethod
    def get_recent_logs_optimized(
        db: Session,
        limit: int = 20
    ) -> List[VehicleLog]:
        """
        Optimized query for recent logs
        Uses index on timestamp
        """
        return db.query(VehicleLog)\
            .order_by(desc(VehicleLog.timestamp))\
            .limit(limit)\
            .all()
    
    @staticmethod
    def get_active_sessions_optimized(db: Session) -> List[VehicleSession]:
        """
        Optimized query for active sessions
        Uses index on status
        """
        return db.query(VehicleSession)\
            .filter(VehicleSession.status == 'ACTIVE')\
            .order_by(desc(VehicleSession.entry_time))\
            .all()
    
    @staticmethod
    def get_today_stats_optimized(db: Session) -> Dict:
        """
        Optimized query for today's statistics
        Uses single query with aggregations
        """
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        stats = db.query(
            func.count(func.distinct(VehicleLog.license_plate)).label('unique_vehicles'),
            func.count(
                func.nullif(VehicleLog.event_type == 'ENTRY', False)
            ).label('entries'),
            func.count(
                func.nullif(VehicleLog.event_type == 'EXIT', False)
            ).label('exits'),
        ).filter(
            VehicleLog.timestamp >= today_start
        ).first()
        
        active_count = db.query(func.count(VehicleSession.id))\
            .filter(VehicleSession.status == 'ACTIVE')\
            .scalar() or 0
        
        avg_duration = db.query(func.avg(VehicleSession.duration_minutes))\
            .filter(
                and_(
                    VehicleSession.entry_time >= today_start,
                    VehicleSession.status == 'COMPLETED'
                )
            ).scalar()
        
        return {
            'total_vehicles_today': stats.unique_vehicles or 0,
            'total_entries_today': stats.entries or 0,
            'total_exits_today': stats.exits or 0,
            'active_sessions': active_count,
            'average_duration_minutes': float(avg_duration) if avg_duration else None
        }
    
    @staticmethod
    def get_logs_with_filters_optimized(
        db: Session,
        license_plate: Optional[str] = None,
        event_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[VehicleLog]:
        """
        Optimized filtered query
        Uses indexes efficiently
        """
        query = db.query(VehicleLog)
        
        filters = []
        
        if license_plate:
            filters.append(VehicleLog.license_plate.ilike(f'%{license_plate}%'))
        
        if event_type:
            filters.append(VehicleLog.event_type == event_type)
        
        if start_date:
            filters.append(VehicleLog.timestamp >= start_date)
        
        if end_date:
            filters.append(VehicleLog.timestamp <= end_date)
        
        if filters:
            query = query.filter(and_(*filters))
        
        return query.order_by(desc(VehicleLog.timestamp))\
            .offset(skip)\
            .limit(limit)\
            .all()
    
    @staticmethod
    def bulk_insert_logs(db: Session, logs: List[Dict]) -> int:
        """
        Bulk insert logs for better performance
        
        Args:
            db: Database session
            logs: List of log dictionaries
        
        Returns:
            Number of records inserted
        """
        if not logs:
            return 0
        
        db.bulk_insert_mappings(VehicleLog, logs)
        db.commit()
        return len(logs)
    
    @staticmethod
    def cleanup_old_logs(
        db: Session,
        days_to_keep: int = 30
    ) -> int:
        """
        Delete logs older than specified days
        
        Args:
            db: Database session
            days_to_keep: Number of days to keep
        
        Returns:
            Number of records deleted
        """
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        deleted = db.query(VehicleLog)\
            .filter(VehicleLog.timestamp < cutoff_date)\
            .delete(synchronize_session=False)
        
        db.commit()
        return deleted
    
    @staticmethod
    def get_hourly_stats(db: Session) -> Dict:
        """
        Get hourly statistics for today
        Optimized aggregation query
        """
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        hourly_data = db.query(
            func.date_trunc('hour', VehicleLog.timestamp).label('hour'),
            VehicleLog.event_type,
            func.count(VehicleLog.id).label('count')
        ).filter(
            VehicleLog.timestamp >= today_start
        ).group_by(
            func.date_trunc('hour', VehicleLog.timestamp),
            VehicleLog.event_type
        ).all()
        
        result = {}
        for hour, event_type, count in hourly_data:
            hour_str = hour.strftime('%H:00')
            if hour_str not in result:
                result[hour_str] = {'entries': 0, 'exits': 0}
            
            if event_type == 'ENTRY':
                result[hour_str]['entries'] = count
            else:
                result[hour_str]['exits'] = count
        
        return result
    
    @staticmethod
    def get_vehicle_history(
        db: Session,
        license_plate: str,
        limit: int = 50
    ) -> Dict:
        """
        Get complete history for a vehicle
        Optimized with joins
        """
        vehicle = db.query(Vehicle)\
            .filter(Vehicle.license_plate == license_plate)\
            .first()
        
        if not vehicle:
            return None
        
        logs = db.query(VehicleLog)\
            .filter(VehicleLog.license_plate == license_plate)\
            .order_by(desc(VehicleLog.timestamp))\
            .limit(limit)\
            .all()
        
        sessions = db.query(VehicleSession)\
            .filter(VehicleSession.license_plate == license_plate)\
            .order_by(desc(VehicleSession.entry_time))\
            .limit(limit)\
            .all()
        
        return {
            'vehicle': vehicle,
            'logs': logs,
            'sessions': sessions,
            'total_visits': len(sessions),
            'last_seen': vehicle.last_seen
        }
    
    @staticmethod
    def analyze_query_performance(db: Session, query_func, *args, **kwargs):
        """
        Analyze query performance
        
        Usage:
            QueryOptimizer.analyze_query_performance(
                db,
                QueryOptimizer.get_recent_logs_optimized,
                limit=100
            )
        """
        start = time.time()
        result = query_func(db, *args, **kwargs)
        elapsed = time.time() - start
        
        print(f"Query executed in {elapsed*1000:.2f}ms")
        print(f"Returned {len(result) if hasattr(result, '__len__') else 'N/A'} results")
        
        return result, elapsed