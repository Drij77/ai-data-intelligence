#!/usr/bin/env python3
"""
Log Analysis Script for AI Data Intelligence Backend

This script provides utilities to analyze application logs for monitoring,
debugging, and performance insights.

Usage:
    python log_analyzer.py [command] [options]

Commands:
    summary     - Show log summary statistics
    errors      - Show recent errors
    performance - Show query performance metrics
    sessions    - Show session activity
    tail        - Show recent log entries

Examples:
    python log_analyzer.py summary
    python log_analyzer.py errors --last 24h
    python log_analyzer.py performance --slow 5.0
    python log_analyzer.py sessions --active
"""

import sys
import re
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import argparse

LOG_FILE = 'app.log'

def parse_log_line(line):
    """Parse a single log line into components."""
    # Format: 2024-01-15 10:30:45,123 - logger_name - LEVEL - message
    pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) - ([^-]+) - (\w+) - (.+)'
    match = re.match(pattern, line.strip())
    if match:
        timestamp_str, logger, level, message = match.groups()
        timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S,%f')
        return {
            'timestamp': timestamp,
            'logger': logger.strip(),
            'level': level,
            'message': message.strip()
        }
    return None

def read_logs(hours=None):
    """Read and parse log entries."""
    logs = []
    try:
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                parsed = parse_log_line(line)
                if parsed:
                    if hours:
                        cutoff = datetime.now() - timedelta(hours=hours)
                        if parsed['timestamp'] > cutoff:
                            logs.append(parsed)
                    else:
                        logs.append(parsed)
    except FileNotFoundError:
        print(f"Log file '{LOG_FILE}' not found.")
        return []

    return logs

def show_summary(logs):
    """Show log summary statistics."""
    if not logs:
        print("No logs found.")
        return

    print("=== Log Summary ===")
    print(f"Total entries: {len(logs)}")
    print(f"Time range: {logs[0]['timestamp']} to {logs[-1]['timestamp']}")

    # Level distribution
    levels = Counter(log['level'] for log in logs)
    print("\nLog levels:")
    for level, count in sorted(levels.items()):
        print(f"  {level}: {count}")

    # Logger distribution
    loggers = Counter(log['logger'] for log in logs)
    print("\nTop loggers:")
    for logger, count in loggers.most_common(5):
        print(f"  {logger}: {count}")

def show_errors(logs, last_hours=None):
    """Show error and warning entries."""
    error_logs = [log for log in logs if log['level'] in ['ERROR', 'WARNING', 'CRITICAL']]

    if last_hours:
        error_logs = [log for log in error_logs if log['timestamp'] > datetime.now() - timedelta(hours=last_hours)]

    if not error_logs:
        print("No errors found.")
        return

    print(f"=== Errors/Warnings ({len(error_logs)} entries) ===")
    for log in sorted(error_logs, key=lambda x: x['timestamp'], reverse=True)[:20]:
        print(f"{log['timestamp']} [{log['level']}] {log['message']}")

def show_performance(logs):
    """Show query performance metrics."""
    query_logs = [log for log in logs if 'Query completed' in log['message']]

    if not query_logs:
        print("No query performance data found.")
        return

    # Extract timing information
    timings = []
    for log in query_logs:
        match = re.search(r'in ([\d.]+)s', log['message'])
        if match:
            timing = float(match.group(1))
            timings.append(timing)

    if timings:
        print("=== Query Performance ===")
        print(f"Total queries: {len(timings)}")
        print(".2f")
        print(".2f")
        print(".2f")

        # Show slowest queries
        print("\nSlowest queries:")
        query_timings = []
        for log in query_logs:
            match = re.search(r'in ([\d.]+)s.*: (\d+) rows', log['message'])
            if match:
                timing = float(match.group(1))
                rows = int(match.group(2))
                query_timings.append((timing, rows, log['timestamp']))

        for timing, rows, timestamp in sorted(query_timings, reverse=True)[:5]:
            print(".2f")

def show_sessions(logs):
    """Show session activity."""
    session_logs = [log for log in logs if 'session' in log['message'].lower()]

    if not session_logs:
        print("No session data found.")
        return

    print("=== Session Activity ===")

    # Count session operations
    operations = Counter()
    active_sessions = set()

    for log in session_logs:
        msg = log['message'].lower()
        if 'created' in msg:
            operations['created'] += 1
        elif 'deleted' in msg:
            operations['deleted'] += 1
        elif 'session info requested' in msg:
            operations['info'] += 1

        # Extract session IDs
        session_match = re.search(r'session ([a-f0-9-]+)', log['message'])
        if session_match:
            active_sessions.add(session_match.group(1))

    print(f"Session operations: {dict(operations)}")
    print(f"Unique sessions seen: {len(active_sessions)}")

def tail_logs(logs, n=10):
    """Show the last n log entries."""
    print(f"=== Last {n} Log Entries ===")
    for log in logs[-n:]:
        print(f"{log['timestamp']} [{log['level']}] {log['logger']}: {log['message']}")

def main():
    parser = argparse.ArgumentParser(description='Log Analysis for AI Data Intelligence')
    parser.add_argument('command', choices=['summary', 'errors', 'performance', 'sessions', 'tail'])
    parser.add_argument('--hours', type=float, help='Limit to last N hours')
    parser.add_argument('--tail-n', type=int, default=10, help='Number of entries for tail command')

    args = parser.parse_args()

    logs = read_logs(args.hours)

    if args.command == 'summary':
        show_summary(logs)
    elif args.command == 'errors':
        show_errors(logs, args.hours)
    elif args.command == 'performance':
        show_performance(logs)
    elif args.command == 'sessions':
        show_sessions(logs)
    elif args.command == 'tail':
        tail_logs(logs, args.tail_n)

if __name__ == '__main__':
    main()