# Alliance University — Virtual Campus Tour Planner
> **Live Demo:** [Open Virtual Campus Tour Planner](https://virtual-campus-tour-planner-qk4vfnbftjdcgcyfwvbn2w.streamlit.app/)

An interactive web application built with **Python**, **Streamlit**, **Matplotlib**, and **Plotly** that computes shortest and step-free walking routes across **Alliance University’s Central Campus (Anekal, Bengaluru)** using **Dijkstra's Algorithm**.

---

## Features

- **Shortest & Step-Free Routing:** Finds optimal walking paths using Dijkstra's shortest-path algorithm with a toggle to filter out non-accessible / stair walkways.
- **Start, Destination & Multi-Stop Tours:** Select a starting point, destination, sample tour preset, or optional intermediate stops along the way.
- **2D Campus Map & Interactive 3D View:**
  - **2D Map:** Displays campus buildings, lawns, active path distances, and an animated **stick-figure walker** with **Walk** and **Stop** controls plus a manual position slider.
  - **3D View:** Renders extruded 3D campus blocks, walkways, and a moving 3D walker that you can rotate and zoom.
- **Custom Walking Pace:** Adjust estimated walk times across *Normal (`1.25 m/s`)*, *Slow / Accessible (`0.90 m/s`)*, and *Brisk (`1.60 m/s`)*.
- **Dark & Light Mode:** Switch themes cleanly across the interface and map views.
- **Bookmarks & Itinerary Export:** Save favorite routes during a session, copy a formatted tour card, or download a `.txt` route summary.

---

## Project Structure

```text
campus-tour-planner/
├── app.py                # Streamlit UI, 2D/3D visualizations, walk controls & export
├── dijkstra.py           # Graph loader, Dijkstra's algorithm & path formatter
├── campus_graph.json     # 14 Central Campus locations (nodes) & walkways (edges)
├── requirements.txt      # Python package dependencies
└── README.md             # Project documentation
