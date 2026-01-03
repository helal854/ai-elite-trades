"""
Unit tests for OutboxService.
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.models.base import Base
from app.models.messaging import OutboxEvent, OutboxStatus, OutboxEventType
from app.services.outbox_service import OutboxService, generate_event_key


# Test database setup
@pytest.fixture(scope="function")
def db_session():
    """Create a test database session."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    yield session
    
    session.close()


@pytest.fixture
def outbox_service(db_session):
    """Create OutboxService instance."""
    return OutboxService(db_session, worker_id="test_worker_123")


class TestOutboxService:
    """Test suite for OutboxService."""
    
    def test_create_event(self, outbox_service, db_session):
        """Test creating a new outbox event."""
        event_key = "signal_open_123_BTCUSDT_LONG"
        payload = {"symbol": "BTCUSDT", "side": "LONG"}
        
        event = outbox_service.create_event(
            event_key=event_key,
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload=payload,
            signal_id=123,
        )
        
        assert event is not None
        assert event.event_key == event_key
        assert event.event_type == OutboxEventType.SIGNAL_OPEN
        assert event.status == OutboxStatus.PENDING
        assert event.retry_count == 0
        assert event.payload_jsonb == payload
        assert event.signal_id == 123
    
    def test_create_duplicate_event(self, outbox_service, db_session):
        """Test that duplicate events are prevented."""
        event_key = "signal_open_123_BTCUSDT_LONG"
        payload = {"symbol": "BTCUSDT", "side": "LONG"}
        
        # Create first event
        event1 = outbox_service.create_event(
            event_key=event_key,
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload=payload,
        )
        
        # Try to create duplicate
        event2 = outbox_service.create_event(
            event_key=event_key,
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload=payload,
        )
        
        assert event1 is not None
        assert event2 is None  # Duplicate prevented
    
    def test_claim_events(self, outbox_service, db_session):
        """Test atomic claiming of events."""
        # Create multiple pending events
        for i in range(5):
            outbox_service.create_event(
                event_key=f"test_event_{i}",
                event_type=OutboxEventType.SIGNAL_OPEN,
                payload={"test": i},
            )
        
        # Claim events
        events = outbox_service.claim_events(batch_size=3)
        
        assert len(events) == 3
        for event in events:
            assert event.status == OutboxStatus.PROCESSING
            assert event.locked_at is not None
            assert event.locked_by == "test_worker_123"
    
    def test_claim_events_skip_locked(self, db_session):
        """Test that locked events are skipped."""
        service1 = OutboxService(db_session, worker_id="worker_1")
        service2 = OutboxService(db_session, worker_id="worker_2")
        
        # Create 3 events
        for i in range(3):
            service1.create_event(
                event_key=f"test_event_{i}",
                event_type=OutboxEventType.SIGNAL_OPEN,
                payload={"test": i},
            )
        
        # Worker 1 claims 2 events
        events1 = service1.claim_events(batch_size=2)
        assert len(events1) == 2
        
        # Worker 2 should only get 1 remaining event
        events2 = service2.claim_events(batch_size=2)
        assert len(events2) == 1
        
        # Verify different workers
        assert events1[0].locked_by == "worker_1"
        assert events2[0].locked_by == "worker_2"
    
    def test_mark_sent(self, outbox_service, db_session):
        """Test marking event as sent."""
        event = outbox_service.create_event(
            event_key="test_event",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "data"},
        )
        
        # Claim and mark sent
        events = outbox_service.claim_events(batch_size=1)
        outbox_service.mark_sent(events[0])
        
        # Verify status
        db_session.refresh(events[0])
        assert events[0].status == OutboxStatus.SENT
        assert events[0].locked_at is None
        assert events[0].locked_by is None
    
    def test_mark_failed_with_retry(self, outbox_service, db_session):
        """Test marking event as failed with retry."""
        event = outbox_service.create_event(
            event_key="test_event",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "data"},
        )
        
        # Claim and mark failed
        events = outbox_service.claim_events(batch_size=1)
        outbox_service.mark_failed(events[0], "Test error message")
        
        # Verify status
        db_session.refresh(events[0])
        assert events[0].status == OutboxStatus.FAILED
        assert events[0].retry_count == 1
        assert events[0].last_error == "Test error message"
        assert events[0].next_retry_at is not None
        assert events[0].locked_at is None
    
    def test_mark_failed_max_retries(self, outbox_service, db_session):
        """Test that event moves to DEAD after max retries."""
        event = outbox_service.create_event(
            event_key="test_event",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "data"},
        )
        
        # Fail 5 times
        for i in range(5):
            events = outbox_service.claim_events(batch_size=1)
            if events:
                outbox_service.mark_failed(events[0], f"Error {i}")
        
        # Verify DEAD status
        db_session.refresh(event)
        assert event.status == OutboxStatus.DEAD
        assert event.retry_count == 5
        assert event.next_retry_at is None
    
    def test_exponential_backoff(self, outbox_service, db_session):
        """Test exponential backoff retry delays."""
        event = outbox_service.create_event(
            event_key="test_event",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "data"},
        )
        
        # First failure
        events = outbox_service.claim_events(batch_size=1)
        outbox_service.mark_failed(events[0], "Error 1")
        db_session.refresh(events[0])
        
        # Should retry in ~10 seconds (2^0 * 10)
        delay1 = (events[0].next_retry_at - datetime.utcnow()).total_seconds()
        assert 8 < delay1 < 12
        
        # Second failure
        events[0].next_retry_at = datetime.utcnow()  # Make it claimable
        events[0].status = OutboxStatus.PENDING
        db_session.commit()
        
        events = outbox_service.claim_events(batch_size=1)
        outbox_service.mark_failed(events[0], "Error 2")
        db_session.refresh(events[0])
        
        # Should retry in ~20 seconds (2^1 * 10)
        delay2 = (events[0].next_retry_at - datetime.utcnow()).total_seconds()
        assert 18 < delay2 < 22
    
    def test_release_stale_locks(self, outbox_service, db_session):
        """Test releasing stale locks."""
        # Create and claim event
        event = outbox_service.create_event(
            event_key="test_event",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "data"},
        )
        
        events = outbox_service.claim_events(batch_size=1)
        
        # Manually set stale lock (6 minutes ago)
        events[0].locked_at = datetime.utcnow() - timedelta(minutes=6)
        db_session.commit()
        
        # Release stale locks
        count = outbox_service.release_stale_locks()
        
        assert count == 1
        db_session.refresh(events[0])
        assert events[0].status == OutboxStatus.PENDING
        assert events[0].locked_at is None
    
    def test_retry_dead_events(self, outbox_service, db_session):
        """Test manually retrying DEAD events."""
        # Create event and move to DEAD
        event = outbox_service.create_event(
            event_key="test_event",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "data"},
        )
        
        event.status = OutboxStatus.DEAD
        event.retry_count = 5
        db_session.commit()
        
        # Retry dead events
        count = outbox_service.retry_dead_events(limit=10)
        
        assert count == 1
        db_session.refresh(event)
        assert event.status == OutboxStatus.PENDING
        assert event.retry_count == 0
    
    def test_get_stats(self, outbox_service, db_session):
        """Test getting outbox statistics."""
        # Create events with different statuses
        for i in range(3):
            event = outbox_service.create_event(
                event_key=f"pending_{i}",
                event_type=OutboxEventType.SIGNAL_OPEN,
                payload={"test": i},
            )
        
        # Create SENT event
        event = outbox_service.create_event(
            event_key="sent_1",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "sent"},
        )
        event.status = OutboxStatus.SENT
        db_session.commit()
        
        # Create DEAD event
        event = outbox_service.create_event(
            event_key="dead_1",
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={"test": "dead"},
        )
        event.status = OutboxStatus.DEAD
        db_session.commit()
        
        # Get stats
        stats = outbox_service.get_stats()
        
        assert stats["pending"] == 3
        assert stats["sent"] == 1
        assert stats["dead"] == 1


class TestGenerateEventKey:
    """Test suite for generate_event_key function."""
    
    def test_generate_event_key_with_extra(self):
        """Test generating event key with extra context."""
        key = generate_event_key("signal_open", 123, "BTCUSDT_LONG")
        assert key == "signal_open_123_BTCUSDT_LONG"
    
    def test_generate_event_key_without_extra(self):
        """Test generating event key without extra context."""
        key = generate_event_key("tp1_hit", 456)
        assert key == "tp1_hit_456"
