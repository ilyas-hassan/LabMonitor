import serial
import json
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from datetime import datetime
import pandas as pd
from collections import deque
import sys
import time

SERIAL_PORT = "/dev/cu.usbmodem21101" 
BAUD_RATE = 115200
MAX_POINTS = 100


timestamps = deque(maxlen=MAX_POINTS)
activities = deque(maxlen=MAX_POINTS)
confidences = deque(maxlen=MAX_POINTS)
sitting_times = deque(maxlen=MAX_POINTS)
sitting_conf = deque(maxlen=MAX_POINTS)
standing_conf = deque(maxlen=MAX_POINTS)
log_data = []

# Setup serial connection
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)  # Wait for connection
    print(f"✓ Connected to {SERIAL_PORT}")
    print("✓ Starting dashboard...")
    print("=" * 50)
except Exception as e:
    print(f"ERROR: Could not connect to {SERIAL_PORT}")
    print(f"Error: {e}")
    sys.exit(1)

# Create figure
fig = plt.figure(figsize=(14, 8))
fig.suptitle(
    "Lab Activity Monitor - Real-Time Dashboard", fontsize=16, fontweight="bold"
)

ax1 = plt.subplot(2, 2, 1)
ax2 = plt.subplot(2, 2, 2)
ax3 = plt.subplot(2, 2, 3)
ax4 = plt.subplot(2, 2, 4)
ax4.axis("off")
status_text = ax4.text(
    0.5,
    0.5,
    "Waiting for data...",
    ha="center",
    va="center",
    fontsize=14,
    bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
)


def update_plot(frame):
    try:
        # Read all available lines
        while ser.in_waiting:
            try:
                line = ser.readline().decode("utf-8", errors="ignore").strip()

                if not line or not line.startswith("{"):
                    continue

                # Parse JSON
                data = json.loads(line)

                # Extract data
                timestamp = data.get("timestamp", 0) / 1000
                activity = data.get("activity", "Unknown")
                confidence = data.get("confidence", 0)
                sitting_time_min = data.get("sitting_time_min", 0)
                sitting_time_sec = data.get("sitting_time_sec", 0)
                sit_conf = data.get("sitting_confidence", 0)
                stand_conf = data.get("standing_confidence", 0)
                alert = data.get("alert", False)

                # Store data
                timestamps.append(len(timestamps))
                activities.append(1 if activity == "Standing" else 0)
                confidences.append(confidence)
                sitting_times.append(sitting_time_min + sitting_time_sec / 60)
                sitting_conf.append(sit_conf)
                standing_conf.append(stand_conf)

                # Log
                log_data.append(
                    {
                        "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "timestamp": timestamp,
                        "activity": activity,
                        "confidence": confidence,
                        "sitting_time_min": sitting_time_min,
                        "sitting_time_sec": sitting_time_sec,
                        "alert": alert,
                    }
                )

                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] {activity} ({confidence:.1f}%) | Sitting: {sitting_time_min}m {sitting_time_sec}s"
                )

            except json.JSONDecodeError:
                continue
            except Exception as e:
                print(f"Parse error: {e}")
                continue

        # Update plots only if we have data
        if len(timestamps) == 0:
            return

        # Plot 1: Activity Timeline
        ax1.clear()
        ax1.set_title("Activity Detection", fontweight="bold")
        ax1.set_xlabel("Time (samples)")
        ax1.set_ylabel("Activity")
        ax1.set_ylim(-0.5, 1.5)
        ax1.set_yticks([0, 1])
        ax1.set_yticklabels(["Sitting", "Standing"])
        ax1.grid(True, alpha=0.3)
        colors = ["#ff6b6b" if a == 0 else "#4ecdc4" for a in activities]
        ax1.scatter(
            list(timestamps),
            list(activities),
            c=colors,
            s=80,
            alpha=0.7,
            edgecolors="black",
        )

        # Plot 2: Confidence
        ax2.clear()
        ax2.set_title("Classification Confidence", fontweight="bold")
        ax2.set_xlabel("Time (samples)")
        ax2.set_ylabel("Confidence (%)")
        ax2.set_ylim(0, 105)
        ax2.grid(True, alpha=0.3)
        if len(timestamps) > 1:
            ax2.plot(
                list(timestamps),
                list(sitting_conf),
                "r-",
                label="Sitting",
                linewidth=2.5,
            )
            ax2.plot(
                list(timestamps),
                list(standing_conf),
                "b-",
                label="Standing",
                linewidth=2.5,
            )
            ax2.fill_between(
                list(timestamps), list(sitting_conf), alpha=0.2, color="red"
            )
            ax2.fill_between(
                list(timestamps), list(standing_conf), alpha=0.2, color="blue"
            )
            ax2.legend(loc="upper right")

        # Plot 3: Sitting Time
        ax3.clear()
        ax3.set_title("Cumulative Sitting Time", fontweight="bold")
        ax3.set_xlabel("Time (samples)")
        ax3.set_ylabel("Minutes")
        ax3.grid(True, alpha=0.3)
        ax3.fill_between(
            list(timestamps), list(sitting_times), alpha=0.4, color="orange"
        )
        ax3.plot(list(timestamps), list(sitting_times), "darkorange", linewidth=2.5)
        if max(sitting_times) > 0:
            ax3.axhline(
                y=30,
                color="red",
                linestyle="--",
                linewidth=2,
                label="Alert (30 min)",
                alpha=0.7,
            )
            ax3.legend(loc="upper left")

        # Status text
        current_activity = "Standing" if activities[-1] == 1 else "Sitting"
        current_conf = confidences[-1]
        current_sit_min = int(sitting_times[-1])
        current_sit_sec = int((sitting_times[-1] % 1) * 60)

        status_str = f"Current Activity: {current_activity}\n"
        status_str += f"Confidence: {current_conf:.1f}%\n"
        status_str += f"Sitting Time: {current_sit_min}m {current_sit_sec}s\n"
        status_str += f"\nTotal Samples: {len(timestamps)}"

        if log_data and log_data[-1].get("alert", False):
            status_str += "\n\n⚠️ ERGONOMICS ALERT!\nTime to stand!"
            status_text.set_bbox(dict(boxstyle="round", facecolor="red", alpha=0.7))
        else:
            if current_activity == "Sitting":
                status_text.set_bbox(
                    dict(boxstyle="round", facecolor="#ffcccb", alpha=0.6)
                )
            else:
                status_text.set_bbox(
                    dict(boxstyle="round", facecolor="lightgreen", alpha=0.6)
                )

        status_text.set_text(status_str)
        status_text.set_fontsize(12)

    except Exception as e:
        print(f"Update error: {e}")


# Animate
ani = animation.FuncAnimation(fig, update_plot, interval=100, cache_frame_data=False)


# Save on close
def on_close(event):
    if log_data:
        df = pd.DataFrame(log_data)
        filename = f"activity_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        df.to_csv(filename, index=False)
        print(f"\n✓ Data saved to {filename}")
    try:
        ser.close()
    except:
        pass
    print("✓ Dashboard closed")


fig.canvas.mpl_connect("close_event", on_close)

plt.tight_layout()
plt.show()
