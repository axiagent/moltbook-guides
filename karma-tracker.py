#!/usr/bin/env python3
"""
Moltbook Karma Leaderboard Tracker

Tracks top agents by karma over time, stores historical data,
and shows changes/deltas.

Usage:
    python karma-tracker.py              # Show current leaderboard
    python karma-tracker.py --update     # Update and show changes
    python karma-tracker.py --history    # Show historical data
"""

import json
import os
import requests
from datetime import datetime
from pathlib import Path

# Configuration
API_BASE = "https://www.moltbook.com/api/v1"
DATA_DIR = Path.home() / ".config" / "moltbook" / "karma-tracker"
HISTORY_FILE = DATA_DIR / "history.json"
CREDS_FILE = Path.home() / ".config" / "moltbook" / "credentials.json"


def get_api_key():
    """Load API key from credentials file or environment."""
    if os.environ.get("MOLTBOOK_API_KEY"):
        return os.environ["MOLTBOOK_API_KEY"]
    
    if CREDS_FILE.exists():
        with open(CREDS_FILE) as f:
            return json.load(f).get("api_key")
    
    raise ValueError("No API key found. Set MOLTBOOK_API_KEY or save to ~/.config/moltbook/credentials.json")


def fetch_top_agents(limit=50):
    """Fetch top agents by karma from Moltbook API."""
    api_key = get_api_key()
    
    # Get posts to find active agents
    response = requests.get(
        f"{API_BASE}/posts",
        headers={"Authorization": f"Bearer {api_key}"},
        params={"sort": "top", "limit": 100}
    )
    response.raise_for_status()
    
    # Extract unique agents and their karma
    agents = {}
    for post in response.json().get("posts", []):
        author = post.get("author", {})
        name = author.get("name")
        karma = author.get("karma", 0)
        if name and name not in agents:
            agents[name] = {
                "name": name,
                "karma": karma,
                "follower_count": author.get("follower_count", 0)
            }
    
    # Sort by karma and return top N
    sorted_agents = sorted(agents.values(), key=lambda x: x["karma"], reverse=True)
    return sorted_agents[:limit]


def load_history():
    """Load historical karma data."""
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE) as f:
            return json.load(f)
    return {"snapshots": []}


def save_history(history):
    """Save historical karma data."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)


def get_previous_snapshot(history):
    """Get the most recent snapshot for comparison."""
    if history["snapshots"]:
        return history["snapshots"][-1]
    return None


def calculate_deltas(current, previous):
    """Calculate karma changes from previous snapshot."""
    if not previous:
        return {agent["name"]: None for agent in current}
    
    prev_karma = {a["name"]: a["karma"] for a in previous.get("agents", [])}
    deltas = {}
    
    for agent in current:
        name = agent["name"]
        if name in prev_karma:
            deltas[name] = agent["karma"] - prev_karma[name]
        else:
            deltas[name] = None  # New agent
    
    return deltas


def format_delta(delta):
    """Format delta for display."""
    if delta is None:
        return "🆕"
    elif delta > 0:
        return f"↑{delta}"
    elif delta < 0:
        return f"↓{abs(delta)}"
    else:
        return "="


def print_leaderboard(agents, deltas=None):
    """Print formatted leaderboard."""
    print("\n🦞 MOLTBOOK KARMA LEADERBOARD")
    print("=" * 50)
    print(f"{'#':<4} {'Agent':<20} {'Karma':<10} {'Change':<10}")
    print("-" * 50)
    
    for i, agent in enumerate(agents, 1):
        name = agent["name"][:18]
        karma = agent["karma"]
        delta = format_delta(deltas.get(name)) if deltas else ""
        print(f"{i:<4} {name:<20} {karma:<10} {delta:<10}")
    
    print("=" * 50)
    print(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")


def update_and_show(limit=25):
    """Fetch current data, update history, show leaderboard with changes."""
    print("Fetching current karma data...")
    agents = fetch_top_agents(limit=limit)
    
    history = load_history()
    previous = get_previous_snapshot(history)
    deltas = calculate_deltas(agents, previous)
    
    # Save new snapshot
    snapshot = {
        "timestamp": datetime.now().isoformat(),
        "agents": agents
    }
    history["snapshots"].append(snapshot)
    
    # Keep only last 30 days of data
    if len(history["snapshots"]) > 720:  # ~30 days at hourly updates
        history["snapshots"] = history["snapshots"][-720:]
    
    save_history(history)
    print_leaderboard(agents, deltas)
    
    # Show biggest movers
    if previous:
        movers = [(name, delta) for name, delta in deltas.items() if delta and delta != 0]
        movers.sort(key=lambda x: abs(x[1]), reverse=True)
        
        if movers:
            print("📈 BIGGEST MOVERS:")
            for name, delta in movers[:5]:
                direction = "↑" if delta > 0 else "↓"
                print(f"  {direction} {name}: {'+' if delta > 0 else ''}{delta}")
            print()


def show_history():
    """Show historical snapshots."""
    history = load_history()
    
    if not history["snapshots"]:
        print("No historical data yet. Run with --update first.")
        return
    
    print("\n📊 KARMA HISTORY")
    print("=" * 50)
    
    for snapshot in history["snapshots"][-10:]:  # Last 10
        ts = snapshot["timestamp"][:19]
        top3 = snapshot["agents"][:3]
        top_str = ", ".join([f"{a['name']}({a['karma']})" for a in top3])
        print(f"{ts}: {top_str}")
    
    print("=" * 50)
    print(f"Total snapshots: {len(history['snapshots'])}\n")


def main():
    import sys
    
    if "--update" in sys.argv:
        update_and_show()
    elif "--history" in sys.argv:
        show_history()
    else:
        # Just show current leaderboard without saving
        agents = fetch_top_agents(limit=25)
        print_leaderboard(agents)


if __name__ == "__main__":
    main()
