"""Task scheduler for daily market analysis."""

import schedule
import time
import logging
import subprocess
import sys
from datetime import datetime
from pytz import timezone

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | SCHEDULER | %(message)s'
)

logger = logging.getLogger(__name__)

# Configuration
RUN_HOUR = 6
RUN_MINUTE = 0
RUN_TIMEZONE = timezone('UTC')

def run_daily_analysis():
    """Run the daily market analysis."""
    logger.info("=" * 80)
    logger.info("🚀 Starting scheduled daily analysis...")
    logger.info("=" * 80)

    try:
        result = subprocess.run(
            [sys.executable, "main.py"],
            capture_output=False,
            timeout=3600  # 1 hour timeout
        )

        if result.returncode == 0:
            logger.info("✅ Analysis completed successfully")
        else:
            logger.error(f"❌ Analysis failed with code {result.returncode}")

    except subprocess.TimeoutExpired:
        logger.error("❌ Analysis timed out")
    except Exception as e:
        logger.error(f"❌ Error running analysis: {e}", exc_info=True)

    logger.info("=" * 80)

def schedule_daily_job():
    """Schedule the daily job."""
    logger.info(f"📅 Scheduling daily analysis at {RUN_HOUR:02d}:{RUN_MINUTE:02d} {RUN_TIMEZONE}")

    # Schedule job
    schedule.every().day.at(f"{RUN_HOUR:02d}:{RUN_MINUTE:02d}").do(run_daily_analysis)

    logger.info("✅ Daily job scheduled")

def start_scheduler():
    """Start the scheduler loop."""
    schedule_daily_job()

    logger.info("\n🎯 Scheduler active. Waiting for scheduled tasks...\n")

    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

    except KeyboardInterrupt:
        logger.info("\n⏹️ Scheduler stopped by user")
    except Exception as e:
        logger.error(f"❌ Scheduler error: {e}", exc_info=True)

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Task Scheduler")
    parser.add_argument("--now", action="store_true", help="Run immediately instead of scheduling")
    parser.add_argument("--hour", type=int, default=RUN_HOUR, help="Hour to run (0-23)")
    parser.add_argument("--minute", type=int, default=RUN_MINUTE, help="Minute to run (0-59)")

    args = parser.parse_args()

    RUN_HOUR = args.hour
    RUN_MINUTE = args.minute

    if args.now:
        logger.info("Running analysis immediately...")
        run_daily_analysis()
    else:
        start_scheduler()
