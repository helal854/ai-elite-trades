"""
RapidAPI Integration Service

Integrates with DevNullZero Binance Futures Leaderboard API via RapidAPI.
"""
import logging
import requests
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.trading import Trader, TraderStatus
from app.services.signal_detection_service import SignalDetectionService

logger = logging.getLogger(__name__)


class RapidAPIService:
    """Service for RapidAPI integration."""
    
    def __init__(self, db: Session, api_key: str, api_host: str = "binance-futures-leaderboard1.p.rapidapi.com"):
        """
        Initialize RapidAPIService.
        
        Args:
            db: Database session
            api_key: RapidAPI key
            api_host: RapidAPI host (default: binance-futures-leaderboard1.p.rapidapi.com)
        """
        self.db = db
        self.api_key = api_key
        self.api_host = api_host
        self.base_url = f"https://{api_host}"
        self.headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": api_host,
        }
        self.detection_service = SignalDetectionService(db)
    
    def fetch_leaderboard(
        self,
        period: str = "DAILY",
        stat_type: str = "ROI",
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Fetch leaderboard data from RapidAPI.
        
        Args:
            period: Time period (DAILY, WEEKLY, MONTHLY, ALL)
            stat_type: Statistic type (ROI, PNL)
            limit: Number of traders to fetch (max 100)
        
        Returns:
            List of trader dictionaries
        
        Example response:
        [
            {
                "encryptedUid": "A1B2C3D4E5F6",
                "nickName": "CryptoKing",
                "userPhotoUrl": "https://...",
                "rank": 5,
                "value": "68.50",  # ROI percentage or PNL USD
                "positionShared": true,
                "twitterUrl": null,
                "kwaiUrl": null
            },
            ...
        ]
        """
        url = f"{self.base_url}/v2/getLeaderboard"
        
        params = {
            "periodType": period,
            "statisticsType": stat_type,
            "tradeType": "PERPETUAL",
            "isTrader": "true",
            "isShared": "true",
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract trader list
            if "data" in data and isinstance(data["data"], list):
                traders = data["data"][:limit]
                logger.info(f"Fetched {len(traders)} traders from leaderboard")
                return traders
            else:
                logger.warning(f"Unexpected response format: {data}")
                return []
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching leaderboard: {e}")
            raise
    
    def fetch_trader_positions(self, encrypted_uid: str) -> List[Dict[str, Any]]:
        """
        Fetch current positions for a trader.
        
        Args:
            encrypted_uid: Trader's encrypted UID from leaderboard
        
        Returns:
            List of position dictionaries
        
        Example response:
        [
            {
                "symbol": "BTCUSDT",
                "entryPrice": "42000.50",
                "markPrice": "42500.00",
                "pnl": "750.25",
                "roe": "0.0119",
                "amount": "1.5",
                "updateTimeStamp": 1704278400000,
                "yellow": false,
                "tradeBefore": false,
                "leverage": 10
            },
            ...
        ]
        """
        url = f"{self.base_url}/v2/getOtherPosition"
        
        params = {
            "encryptedUid": encrypted_uid,
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract position list
            if "data" in data and "otherPositionRetList" in data["data"]:
                positions = data["data"]["otherPositionRetList"]
                logger.info(f"Fetched {len(positions)} positions for trader {encrypted_uid}")
                return positions
            else:
                logger.warning(f"Unexpected response format for positions: {data}")
                return []
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching positions for {encrypted_uid}: {e}")
            raise
    
    def sync_traders(self, limit: int = 100) -> Dict[str, Any]:
        """
        Sync traders from RapidAPI leaderboard to database.
        
        Args:
            limit: Number of top traders to sync (max 100)
        
        Returns:
            Sync results dictionary
        """
        try:
            # Fetch leaderboard
            leaderboard = self.fetch_leaderboard(limit=limit)
            
            if not leaderboard:
                logger.warning("No traders fetched from leaderboard")
                return {
                    "success": True,
                    "traders_synced": 0,
                    "traders_created": 0,
                    "traders_updated": 0,
                }
            
            traders_created = 0
            traders_updated = 0
            
            for rank, trader_data in enumerate(leaderboard, start=1):
                encrypted_uid = trader_data.get("encryptedUid")
                
                if not encrypted_uid:
                    logger.warning(f"Trader at rank {rank} missing encryptedUid, skipping")
                    continue
                
                # Check if trader exists
                trader = (
                    self.db.query(Trader)
                    .filter(Trader.source_uid == encrypted_uid)
                    .first()
                )
                
                # Extract trader info
                name = trader_data.get("nickName", f"Trader_{encrypted_uid[:8]}")
                win_rate = None
                roi_30d = None
                pnl_30d_usd = None
                
                # Parse value based on stat type (ROI or PNL)
                value_str = trader_data.get("value", "0")
                try:
                    value = float(value_str)
                    # Assume ROI for now (can be enhanced with stat_type detection)
                    roi_30d = value
                except ValueError:
                    logger.warning(f"Invalid value for trader {encrypted_uid}: {value_str}")
                
                profile_url = f"https://www.binance.com/en/futures-activity/leaderboard/user?encryptedUid={encrypted_uid}"
                
                if trader:
                    # Update existing trader
                    trader.name = name
                    trader.roi_30d = roi_30d
                    trader.pnl_30d_usd = pnl_30d_usd
                    trader.last_synced_at = datetime.utcnow()
                    trader.meta_json = {
                        "rank": rank,
                        "position_shared": trader_data.get("positionShared", False),
                        "photo_url": trader_data.get("userPhotoUrl"),
                    }
                    traders_updated += 1
                else:
                    # Create new trader
                    trader = Trader(
                        source_uid=encrypted_uid,
                        name=name,
                        roi_30d=roi_30d,
                        pnl_30d_usd=pnl_30d_usd,
                        profile_url=profile_url,
                        status=TraderStatus.ACTIVE,
                        last_synced_at=datetime.utcnow(),
                        meta_json={
                            "rank": rank,
                            "position_shared": trader_data.get("positionShared", False),
                            "photo_url": trader_data.get("userPhotoUrl"),
                        },
                    )
                    self.db.add(trader)
                    traders_created += 1
            
            self.db.commit()
            
            logger.info(
                f"Synced {len(leaderboard)} traders: "
                f"{traders_created} created, {traders_updated} updated"
            )
            
            return {
                "success": True,
                "traders_synced": len(leaderboard),
                "traders_created": traders_created,
                "traders_updated": traders_updated,
            }
        
        except Exception as e:
            logger.error(f"Error syncing traders: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    def sync_trader_positions(self, trader: Trader) -> Dict[str, Any]:
        """
        Sync positions for a single trader.
        
        Args:
            trader: Trader object
        
        Returns:
            Sync results dictionary
        """
        try:
            # Fetch positions
            positions = self.fetch_trader_positions(trader.source_uid)
            
            if not positions:
                logger.info(f"No positions found for trader {trader.name}")
                return {
                    "success": True,
                    "trader_id": trader.id,
                    "positions_count": 0,
                    "snapshot_created": False,
                }
            
            # Create snapshot
            snapshot = self.detection_service.create_snapshot(
                trader=trader,
                raw_positions=positions,
                timestamp=datetime.utcnow(),
            )
            
            logger.info(
                f"Synced {len(positions)} positions for trader {trader.name}, "
                f"created snapshot {snapshot.id}"
            )
            
            return {
                "success": True,
                "trader_id": trader.id,
                "trader_name": trader.name,
                "positions_count": len(positions),
                "snapshot_id": snapshot.id,
                "snapshot_created": True,
            }
        
        except Exception as e:
            logger.error(f"Error syncing positions for trader {trader.id}: {e}", exc_info=True)
            raise
    
    def sync_all_positions(self) -> Dict[str, Any]:
        """
        Sync positions for all active traders.
        
        Returns:
            Sync results dictionary
        """
        # Get all active traders
        traders = (
            self.db.query(Trader)
            .filter(Trader.status == TraderStatus.ACTIVE)
            .all()
        )
        
        if not traders:
            logger.info("No active traders found")
            return {
                "success": True,
                "traders_processed": 0,
                "snapshots_created": 0,
            }
        
        results = []
        snapshots_created = 0
        
        for trader in traders:
            try:
                result = self.sync_trader_positions(trader)
                results.append(result)
                
                if result.get("snapshot_created"):
                    snapshots_created += 1
            
            except Exception as e:
                logger.error(f"Error syncing trader {trader.id}: {e}")
                results.append({
                    "success": False,
                    "trader_id": trader.id,
                    "error": str(e),
                })
        
        logger.info(
            f"Synced positions for {len(traders)} traders, "
            f"created {snapshots_created} snapshots"
        )
        
        return {
            "success": True,
            "traders_processed": len(traders),
            "snapshots_created": snapshots_created,
            "results": results,
        }
