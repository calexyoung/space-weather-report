#!/usr/bin/env python
"""
Space Weather Report Launcher
Provides options to run the application in CLI or GUI mode
"""

import sys
import argparse
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser(
        description="Space Weather Report Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  launcher.py           # Run in GUI mode (default)
  launcher.py --gui     # Run in GUI mode
  launcher.py --cli     # Run in CLI mode (single execution)
  launcher.py --daemon  # Run in CLI daemon mode (scheduled)
        """
    )
    
    # Mode selection
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--gui", 
        action="store_true", 
        help="Run in GUI mode (default)"
    )
    mode_group.add_argument(
        "--cli", 
        action="store_true", 
        help="Run in CLI mode (single execution)"
    )
    mode_group.add_argument(
        "--daemon", 
        action="store_true", 
        help="Run in CLI daemon mode with scheduling"
    )
    
    # Additional options
    parser.add_argument(
        "--test", 
        action="store_true", 
        help="Run in test mode (doesn't save to Obsidian)"
    )
    
    args = parser.parse_args()
    
    # Default to GUI mode if no mode specified
    if not args.cli and not args.daemon:
        args.gui = True
    
    try:
        if args.gui:
            # Run GUI mode
            print("Starting Space Weather Report GUI...")
            from gui_app import main as gui_main
            gui_main()
            
        elif args.cli:
            # Run CLI mode (single execution)
            print("Running Space Weather Report in CLI mode...")
            if args.test:
                # Run test mode
                from example_usage import main as test_main
                test_main()
            else:
                # Run normal mode
                from main import main as cli_main
                cli_main()
                
        elif args.daemon:
            # Run daemon mode with scheduling
            print("Starting Space Weather Report daemon...")
            print("Press Ctrl+C to stop")
            
            import schedule
            import time
            from main import main as cli_main
            from dotenv import load_dotenv
            
            load_dotenv()
            schedule_time = os.getenv("SCHEDULE_TIME", "09:00")
            
            # Schedule the job
            schedule.every().day.at(schedule_time).do(cli_main)
            print(f"Scheduled to run daily at {schedule_time}")
            
            # Run once immediately if requested
            if input("Run once now? (y/n): ").lower() == 'y':
                cli_main()
            
            # Keep running
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
    except KeyboardInterrupt:
        print("\nShutting down...")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()