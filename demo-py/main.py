#!/usr/bin/env python
import sys
from src.container import Container

def main():
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    if hasattr(sys.stderr, 'reconfigure'):
        try:
            sys.stderr.reconfigure(encoding='utf-8')
        except Exception:
            pass

    try:
        container = Container()
        container.db_provider.initialize_database()
        container.cli_app.run()
    except KeyboardInterrupt:
        print("\n[Application interrupted by user. Exiting...]")
        sys.exit(0)
    except Exception as e:
        print(f"\n[Fatal System Error] Application failed to start: {e}")
        print("Please check your .env file and ensure MySQL is running.")
        sys.exit(1)

if __name__ == "__main__":
    main()
