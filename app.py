import json
import math
import time
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import plotly.graph_objects as go
import streamlit as st
from dijkstra import dijkstra, format_path, load_graph

st.set_page_config(
    page_title="Alliance University — Campus Tour Planner",
    page_icon="🧭",
    layout="wide",
)

WALK_PACES = {
    "Normal (1.25 m/s)": 1.25,
    "Slow / Accessible (0.9 m/s)": 0.90,
    "Brisk (1.6 m/s)": 1.60,
}

THEMES = {
    "Dark": {
        "bg": "#0e141b",
        "card": "#161f2a",
        "border": "#2b394a",
        "sub": "#1c2736",
        "text": "#f8fafc",
        "muted": "#cbd5e1",
        "map_bg": "#121a24",
        "lawn": "#152e29",
        "road": "#475569",
        "stair": "#fb7185",
        "route": "#fb923c",
        "start_col": "#fb923c",
        "end_col": "#2dd4bf",
        "label_bg": "#0e141b",
        "banner_bg": "rgba(20, 184, 166, 0.16)",
        "banner_border": "#2dd4bf",
        "tag_bg": "#1e3a3a",
        "tag_fg": "#99f6e4",
    },
    "Light": {
        "bg": "#f8fafc",
        "card": "#ffffff",
        "border": "#cbd5e1",
        "sub": "#f1f5f9",
        "text": "#0f172a",
        "muted": "#334155",
        "map_bg": "#f1f5f9",
        "lawn": "#ccfbf1",
        "road": "#94a3b8",
        "stair": "#e11d48",
        "route": "#ea580c",
        "start_col": "#ea580c",
        "end_col": "#0d9488",
        "label_bg": "#ffffff",
        "banner_bg": "#f0fdfa",
        "banner_border": "#0d9488",
        "tag_bg": "#ccfbf1",
        "tag_fg": "#115e59",
    },
}

BUILDING_COLORS = {
    "entrance": ("#172554", "#38bdf8"),
    "academic": ("#271936", "#fb923c"),
    "facility": ("#102a2e", "#2dd4bf"),
    "dining": ("#2e1624", "#f472b6"),
    "sports": ("#132a1e", "#4ade80"),
    "residential": ("#2b2113", "#facc15"),
}

BUILDING_HEIGHTS = {
    "entrance": 0.45,
    "academic": 0.95,
    "facility": 0.85,
    "dining": 0.50,
    "sports": 0.14,
    "residential": 1.05,
}

PRESET_TOURS = {
    "Pick My Own Start & End": None,
    "New Visitor Tour (Gate → Library → Food Court)": ["N1", "N3", "N7"],
    "Classes Tour (Admin → LC-1 → LC-3)": ["N2", "N4", "N6"],
    "Hostel to Campus (HOR-1 → Library → LC-2)": ["N13", "N3", "N5"],
    "Food & Sports (Food Court → Activity → Cricket Ground)": ["N7", "N9", "N12"],
}


def format_walk_time(meters, speed_mps):
    if meters <= 0:
        return "0 min"
    total_sec = round(meters / speed_mps)
    mins, secs = divmod(total_sec, 60)
    if mins == 0:
        return f"~{secs} sec"
    return f"~{mins}m {secs}s" if secs else f"~{mins} min"


def find_edge_info(edges, u, v, accessible_only=False):
    for e in edges:
        if accessible_only and not e.get("accessible", True):
            continue
        if (e["from"] == u and e["to"] == v) or (e["from"] == v and e["to"] == u):
            return e
    return None


def compute_tour(data, stop_ids, accessible_only=False):
    nodes, adj = load_graph("campus_graph.json", accessible_only=accessible_only)
    if len(stop_ids) < 2:
        return 0, stop_ids, []

    total_dist = 0
    full_path = []
    legs = []

    for i in range(len(stop_ids) - 1):
        s_id, d_id = stop_ids[i], stop_ids[i + 1]
        if s_id == d_id:
            if not full_path:
                full_path.append(s_id)
            continue

        seg_dist, seg_path = dijkstra(nodes, adj, s_id, d_id)
        if seg_path is None:
            return None, None, None

        total_dist += seg_dist
        full_path.extend(seg_path if not full_path else seg_path[1:])

        for j in range(len(seg_path) - 1):
            u, v = seg_path[j], seg_path[j + 1]
            edge = find_edge_info(data["edges"], u, v, accessible_only=accessible_only)
            legs.append(
                {
                    "from_name": nodes[u]["name"],
                    "to_name": nodes[v]["name"],
                    "distance": edge["distance"] if edge else 0,
                    "path_type": edge.get("path_type", "Campus path") if edge else "Campus path",
                    "accessible": edge.get("accessible", True) if edge else True,
                }
            )

    return total_dist, full_path, legs


def walker_coords(positions, path, progress):
    if not path or len(path) < 2:
        return positions[path[0]] if path else (0, 0)
    segs = len(path) - 1
    scaled = max(0.0, min(1.0, progress)) * segs
    idx = min(int(scaled), segs - 1)
    t_local = scaled - idx
    x1, y1 = positions[path[idx]]
    x2, y2 = positions[path[idx + 1]]
    return (x1 + (x2 - x1) * t_local, y1 + (y2 - y1) * t_local)


def draw_stick_human(ax, x, y, progress, color="#ffffff", outline="#ea580c"):
    stride = math.sin(progress * 28.0) * 0.11
    bob = abs(math.cos(progress * 28.0)) * 0.03

    head_y = y + 0.36 + bob
    neck_y = y + 0.27 + bob
    hip_y = y + 0.11 + bob
    foot_y = y - 0.07

    ax.scatter([x], [y + 0.14], s=260, color="#0f172a", alpha=0.55, zorder=9)
    ax.add_patch(
        patches.Circle(
            (x, head_y),
            radius=0.065,
            facecolor=color,
            edgecolor=outline,
            linewidth=1.7,
            zorder=11,
        )
    )
    ax.plot([x, x], [neck_y, hip_y], color=color, linewidth=2.4, solid_capstyle="round", zorder=11)
    ax.plot([x, x], [neck_y, hip_y], color=outline, linewidth=1.0, alpha=0.7, zorder=10)
    ax.plot(
        [x - stride, x, x + stride],
        [neck_y - 0.11, neck_y - 0.02, neck_y - 0.11],
        color=color,
        linewidth=2.0,
        solid_capstyle="round",
        zorder=11,
    )
    ax.plot([x, x - stride], [hip_y, foot_y], color=color, linewidth=2.2, solid_capstyle="round", zorder=11)
    ax.plot([x, x + stride], [hip_y, foot_y], color=color, linewidth=2.2, solid_capstyle="round", zorder=11)


def draw_spacious_map(data, active_path, accessible_only, walker_progress, theme_name):
    t = THEMES[theme_name]
    nodes = data["nodes"]
    edges = data["edges"]
    positions = {n["id"]: (n["x"], n["y"]) for n in nodes}

    active_pairs = set()
    if active_path and len(active_path) > 1:
        for i in range(len(active_path) - 1):
            a, b = active_path[i], active_path[i + 1]
            active_pairs.add((a, b))
            active_pairs.add((b, a))

    active_set = set(active_path or [])
    start_id = active_path[0] if active_path else None
    end_id = active_path[-1] if active_path else None

    fig, ax = plt.subplots(figsize=(9.6, 7.4))
    fig.patch.set_facecolor(t["map_bg"])
    ax.set_facecolor(t["map_bg"])

    lawns = [
        (1.5, 3.6, 1.3, 1.2),
        (4.8, 3.6, 1.4, 0.95),
        (5.7, 6.4, 1.9, 1.15),
        (2.3, 6.3, 1.0, 0.85),
    ]
    for lx, ly, lw, lh in lawns:
        ax.add_patch(
            patches.FancyBboxPatch(
                (lx - lw / 2, ly - lh / 2),
                lw,
                lh,
                boxstyle="round,pad=0.06,rounding_size=0.25",
                facecolor=t["lawn"],
                edgecolor="none",
                alpha=0.7,
                zorder=1,
            )
        )

    for edge in edges:
        u, v = edge["from"], edge["to"]
        if (u, v) in active_pairs:
            continue
        x1, y1 = positions[u]
        x2, y2 = positions[v]
        is_acc = edge.get("accessible", True)

        if accessible_only and not is_acc:
            continue
        elif not is_acc:
            ax.plot([x1, x2], [y1, y2], color=t["stair"], linestyle="--", linewidth=1.4, alpha=0.65, zorder=2)
        else:
            ax.plot([x1, x2], [y1, y2], color=t["road"], linestyle="-", linewidth=1.4, alpha=0.55, zorder=2)

    if active_path and len(active_path) > 1:
        for i in range(len(active_path) - 1):
            u, v = active_path[i], active_path[i + 1]
            x1, y1 = positions[u]
            x2, y2 = positions[v]
            ax.plot([x1, x2], [y1, y2], color=t["route"], linewidth=4.2, zorder=3)

            edge = find_edge_info(edges, u, v, accessible_only=accessible_only)
            dist_lbl = f"{edge['distance']}m" if edge else ""
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(
                mx,
                my + 0.18,
                dist_lbl,
                color=t["text"],
                fontsize=7.6,
                fontweight="bold",
                ha="center",
                va="center",
                bbox=dict(boxstyle="round,pad=0.16", facecolor=t["label_bg"], edgecolor=t["route"], lw=0.9),
                zorder=5,
            )

    for idx, node in enumerate(nodes):
        nid = node["id"]
        x, y = positions[nid]
        ntype = node.get("type", "facility")
        fill_col, roof_col = BUILDING_COLORS.get(ntype, ("#1e293b", "#94a3b8"))
        in_route = nid in active_set

        w, h = 0.96, 0.56
        border_col = (
            t["start_col"] if nid == start_id
            else t["end_col"] if nid == end_id
            else t["route"] if in_route
            else roof_col
        )
        lw = 2.8 if nid in (start_id, end_id) else (2.1 if in_route else 1.2)
        alpha = 1.0 if in_route else 0.75

        ax.add_patch(
            patches.FancyBboxPatch(
                (x - w / 2, y - h / 2),
                w,
                h,
                boxstyle="round,pad=0.02,rounding_size=0.10",
                facecolor=fill_col if theme_name == "Dark" else t["card"],
                edgecolor=border_col,
                linewidth=lw,
                alpha=alpha,
                zorder=6,
            )
        )
        ax.add_patch(
            patches.FancyBboxPatch(
                (x - w / 2 + 0.03, y + h / 2 - 0.14),
                w - 0.06,
                0.12,
                boxstyle="round,pad=0.01,rounding_size=0.05",
                facecolor=roof_col,
                edgecolor="none",
                alpha=alpha,
                zorder=7,
            )
        )
        ax.text(
            x,
            y - 0.06,
            nid,
            color=t["text"],
            fontsize=8.0,
            fontweight="bold",
            ha="center",
            va="center",
            zorder=8,
        )

        place_above = (idx % 2 == 1) and (y < 7.6)
        ly = (y + h / 2 + 0.18) if place_above else (y - h / 2 - 0.16)
        lva = "bottom" if place_above else "top"

        ax.text(
            x,
            ly,
            node["name"],
            color=t["text"] if in_route else t["muted"],
            fontsize=7.7,
            fontweight="bold" if in_route else "normal",
            ha="center",
            va=lva,
            bbox=dict(
                boxstyle="round,pad=0.14",
                facecolor=t["label_bg"],
                edgecolor=border_col if in_route else t["border"],
                linewidth=0.75,
                alpha=0.94,
            ),
            zorder=9,
        )

    if active_path and len(active_path) > 1:
        wx, wy = walker_coords(positions, active_path, walker_progress)
        draw_stick_human(
            ax,
            wx,
            wy,
            walker_progress,
            color="#ffffff" if theme_name == "Dark" else "#0f172a",
            outline=t["start_col"],
        )

    ax.set_xlim(-0.2, 9.0)
    ax.set_ylim(0.1, 9.1)
    ax.axis("off")
    plt.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig


def add_3d_box(fig, cx, cy, w, d, h, color, opacity=0.9, name=""):
    """Adds an extruded 3D building prism to a Plotly 3D figure."""
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - d / 2, cy + d / 2
    z0, z1 = 0.0, h

    vx = [x0, x1, x1, x0, x0, x1, x1, x0]
    vy = [y0, y0, y1, y1, y0, y0, y1, y1]
    vz = [z0, z0, z0, z0, z1, z1, z1, z1]

    # 12 triangles forming the 6 faces of the box
    i_idx = [0, 0, 4, 4, 0, 0, 1, 1, 2, 2, 3, 3]
    j_idx = [1, 2, 5, 6, 1, 5, 2, 6, 3, 7, 0, 4]
    k_idx = [2, 3, 6, 7, 5, 4, 6, 5, 7, 6, 4, 7]

    fig.add_trace(
        go.Mesh3d(
            x=vx,
            y=vy,
            z=vz,
            i=i_idx,
            j=j_idx,
            k=k_idx,
            color=color,
            opacity=opacity,
            name=name,
            hoverinfo="name",
            flatshading=True,
            lighting=dict(ambient=0.65, diffuse=0.8, roughness=0.4),
        )
    )


def draw_3d_campus(data, active_path, accessible_only, walker_progress, theme_name):
    t = THEMES[theme_name]
    nodes = data["nodes"]
    edges = data["edges"]
    positions = {n["id"]: (n["x"], n["y"]) for n in nodes}

    active_pairs = set()
    if active_path and len(active_path) > 1:
        for i in range(len(active_path) - 1):
            a, b = active_path[i], active_path[i + 1]
            active_pairs.add((a, b))
            active_pairs.add((b, a))

    active_set = set(active_path or [])
    start_id = active_path[0] if active_path else None
    end_id = active_path[-1] if active_path else None

    fig = go.Figure()

    # Campus ground plane
    fig.add_trace(
        go.Mesh3d(
            x=[-0.5, 9.2, 9.2, -0.5],
            y=[-0.2, -0.2, 9.2, 9.2],
            z=[-0.02, -0.02, -0.02, -0.02],
            i=[0, 0],
            j=[1, 2],
            k=[2, 3],
            color="#132229" if theme_name == "Dark" else "#e2e8f0",
            opacity=1.0,
            hoverinfo="skip",
        )
    )

    # Green lawn patches on ground
    for lx, ly, lw, lh in [(1.5, 3.6, 1.4, 1.3), (4.8, 3.6, 1.5, 1.0), (5.7, 6.4, 2.0, 1.2)]:
        fig.add_trace(
            go.Mesh3d(
                x=[lx - lw / 2, lx + lw / 2, lx + lw / 2, lx - lw / 2],
                y=[ly - lh / 2, ly - lh / 2, ly + lh / 2, ly + lh / 2],
                z=[0.0, 0.0, 0.0, 0.0],
                i=[0, 0],
                j=[1, 2],
                k=[2, 3],
                color=t["lawn"],
                opacity=0.85,
                hoverinfo="skip",
            )
        )

    # Background walkways
    for edge in edges:
        u, v = edge["from"], edge["to"]
        if (u, v) in active_pairs:
            continue
        is_acc = edge.get("accessible", True)
        if accessible_only and not is_acc:
            continue
        x1, y1 = positions[u]
        x2, y2 = positions[v]
        fig.add_trace(
            go.Scatter3d(
                x=[x1, x2],
                y=[y1, y2],
                z=[0.03, 0.03],
                mode="lines",
                line=dict(
                    color=t["stair"] if not is_acc else t["road"],
                    width=4,
                    dash="dash" if not is_acc else "solid",
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    # Active 3D route ribbon
    if active_path and len(active_path) > 1:
        rx = [positions[nid][0] for nid in active_path]
        ry = [positions[nid][1] for nid in active_path]
        rz = [0.06] * len(active_path)
        fig.add_trace(
            go.Scatter3d(
                x=rx,
                y=ry,
                z=rz,
                mode="lines+markers",
                line=dict(color=t["route"], width=9),
                marker=dict(size=4, color=t["route"]),
                name="Active Route",
                hoverinfo="skip",
                showlegend=False,
            )
        )

    # 3D Buildings & floating rooftop labels
    label_x, label_y, label_z, label_text = [], [], [], []
    for node in nodes:
        nid = node["id"]
        x, y = positions[nid]
        ntype = node.get("type", "facility")
        _, roof_col = BUILDING_COLORS.get(ntype, ("#1e293b", "#94a3b8"))
        bh = BUILDING_HEIGHTS.get(ntype, 0.65)
        in_route = nid in active_set

        b_color = (
            t["start_col"] if nid == start_id
            else t["end_col"] if nid == end_id
            else t["route"] if in_route
            else roof_col
        )
        add_3d_box(
            fig,
            x,
            y,
            w=0.82,
            d=0.52,
            h=bh,
            color=b_color,
            opacity=0.96 if in_route else 0.72,
            name=f"{node['name']} ({nid})",
        )

        label_x.append(x)
        label_y.append(y)
        label_z.append(bh + 0.18)
        label_text.append(f"{node['name']} ({nid})")

    fig.add_trace(
        go.Scatter3d(
            x=label_x,
            y=label_y,
            z=label_z,
            mode="text",
            text=label_text,
            textposition="top center",
            textfont=dict(color=t["text"], size=11),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # 3D Stick-Figure Walker along route
    if active_path and len(active_path) > 1:
        wx, wy = walker_coords(positions, active_path, walker_progress)
        stride = math.sin(walker_progress * 28.0) * 0.12
        walker_col = "#ffffff" if theme_name == "Dark" else "#0f172a"

        # Legs & torso in 3D
        fig.add_trace(
            go.Scatter3d(
                x=[wx - stride, wx, wx + stride, None, wx, wx],
                y=[wy, wy, wy, None, wy, wy],
                z=[0.06, 0.28, 0.06, None, 0.28, 0.52],
                mode="lines",
                line=dict(color=walker_col, width=6),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        # Head
        fig.add_trace(
            go.Scatter3d(
                x=[wx],
                y=[wy],
                z=[0.60],
                mode="markers",
                marker=dict(size=7, color=t["start_col"], line=dict(color=walker_col, width=2)),
                name="Walker",
                hoverinfo="name",
                showlegend=False,
            )
        )

    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        height=540,
        paper_bgcolor=t["map_bg"],
        scene=dict(
            bgcolor=t["map_bg"],
            xaxis=dict(visible=False, range=[-0.6, 9.3]),
            yaxis=dict(visible=False, range=[-0.3, 9.3]),
            zaxis=dict(visible=False, range=[-0.05, 2.2]),
            aspectmode="manual",
            aspectratio=dict(x=1.25, y=1.25, z=0.45),
            camera=dict(eye=dict(x=1.35, y=-1.45, z=1.15)),
        ),
    )
    return fig


# Session State Initialization
if "walk_running" not in st.session_state:
    st.session_state.walk_running = False
if "walk_pos" not in st.session_state:
    st.session_state.walk_pos = 0.0
if "saved_routes" not in st.session_state:
    st.session_state.saved_routes = []
if "start_idx" not in st.session_state:
    st.session_state.start_idx = 0
if "end_idx" not in st.session_state:
    st.session_state.end_idx = 5

head_l, head_r = st.columns([5.2, 1.2])
with head_r:
    theme_mode = st.radio("Theme", ["Dark", "Light"], horizontal=True, label_visibility="collapsed")

t = THEMES[theme_mode]

st.markdown(
    f"""
    <style>
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
            background-color: {t["bg"]};
            color: {t["text"]};
        }}
        h1, h2, h3, h4, p, label, .stMarkdown, .stMarkdown p {{
            color: {t["text"]} !important;
        }}
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {{
            color: {t["muted"]} !important;
        }}
        [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {{
            color: {t["muted"]} !important;
        }}
        [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
            color: {t["text"]} !important;
        }}
        button[data-baseweb="tab"] {{
            color: {t["muted"]} !important;
            background-color: transparent !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {t["text"]} !important;
            border-bottom-color: {t["route"]} !important;
        }}
        span[data-baseweb="tag"] {{
            background-color: {t["tag_bg"]} !important;
            color: {t["tag_fg"]} !important;
        }}
        span[data-baseweb="tag"] * {{
            color: {t["tag_fg"]} !important;
        }}
        .clean-header {{
            padding: 6px 0 12px 0;
            border-bottom: 1px solid {t["border"]};
            margin-bottom: 16px;
        }}
        .clean-title {{
            font-size: 1.7rem;
            font-weight: 700;
            margin: 0;
            color: {t["text"]} !important;
        }}
        .clean-sub {{
            font-size: 0.94rem;
            color: {t["muted"]} !important;
            margin-top: 3px;
        }}
        .route-banner {{
            background-color: {t["banner_bg"]};
            border: 1px solid {t["banner_border"]};
            color: {t["text"]} !important;
            padding: 10px 14px;
            border-radius: 10px;
            font-weight: 600;
            font-size: 0.92rem;
            margin-bottom: 12px;
        }}
        .step-row {{
            background-color: {t["sub"]};
            border-left: 4px solid {t["route"]};
            color: {t["text"]} !important;
            padding: 9px 12px;
            border-radius: 0 8px 8px 0;
            margin-bottom: 8px;
            font-size: 0.9rem;
        }}
        .step-sub {{
            color: {t["muted"]} !important;
            font-size: 0.82rem;
            margin-top: 2px;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

with head_l:
    st.markdown(
        """
        <div class="clean-header">
            <div class="clean-title">Alliance University — Campus Tour Planner</div>
            <div class="clean-sub">Explore 2D & 3D shortest or step-free routes across Central Campus</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

data = json.loads(Path("campus_graph.json").read_text(encoding="utf-8"))
nodes_by_id = {n["id"]: n for n in data["nodes"]}
label_to_id = {f"{n['name']} ({n['id']})": n["id"] for n in data["nodes"]}
id_to_label = {v: k for k, v in label_to_id.items()}
all_labels = list(label_to_id.keys())

c_start, c_end, c_pace, c_acc = st.columns([2.0, 2.0, 1.5, 1.3])
with c_start:
    start_label = st.selectbox("From (Start)", options=all_labels, index=st.session_state.start_idx)
    st.session_state.start_idx = all_labels.index(start_label)
with c_end:
    end_label = st.selectbox("To (Destination)", options=all_labels, index=st.session_state.end_idx)
    st.session_state.end_idx = all_labels.index(end_label)
with c_pace:
    pace_label = st.selectbox("Walking Pace", list(WALK_PACES.keys()))
    walk_speed = WALK_PACES[pace_label]
with c_acc:
    st.write("")
    st.write("")
    accessible_only = st.checkbox("Avoid Stairs (Step-Free)")

c_pre, c_mid = st.columns([2.0, 3.7])
with c_pre:
    preset_name = st.selectbox("Sample Tours", list(PRESET_TOURS.keys()))
with c_mid:
    preset_list = PRESET_TOURS[preset_name]
    default_via = [id_to_label[i] for i in preset_list[1:-1] if i in id_to_label] if (preset_list and len(preset_list) > 2) else []
    via_labels = st.multiselect(
        "Extra Stops on the Way (Optional)",
        options=all_labels,
        default=default_via,
    )

start_id = label_to_id[start_label]
end_id = label_to_id[end_label]
via_ids = [label_to_id[lbl] for lbl in via_labels if label_to_id[lbl] not in (start_id, end_id)]
stop_ids = [start_id] + via_ids + [end_id]

if start_id == end_id and not via_ids:
    st.info("You are already at that spot (0 m | 0 min).")
else:
    total_dist, full_path, legs = compute_tour(data, stop_ids, accessible_only=accessible_only)

    if total_dist is None:
        st.warning("No step-free path connects these stops. Try unchecking **Avoid Stairs (Step-Free)**.")
    else:
        walk_time_str = format_walk_time(total_dist, walk_speed)

        m1, m2, m3 = st.columns(3)
        m1.metric("Distance", f"{total_dist} m")
        m2.metric("Walk Time", walk_time_str)
        m3.metric("Stops", f"{len(full_path)} places")

        b_left, b_right = st.columns([4.8, 1.2])
        with b_left:
            st.markdown(
                f'<div class="route-banner">Best Path: {format_path(nodes_by_id, full_path)}</div>',
                unsafe_allow_html=True,
            )
        with b_right:
            if st.button("⭐ Bookmark Route", use_container_width=True):
                bookmark_entry = {
                    "title": f"{nodes_by_id[start_id]['name']} → {nodes_by_id[end_id]['name']}",
                    "start_idx": st.session_state.start_idx,
                    "end_idx": st.session_state.end_idx,
                    "distance": total_dist,
                    "walk_time": walk_time_str,
                    "path_str": format_path(nodes_by_id, full_path),
                }
                if not any(r["path_str"] == bookmark_entry["path_str"] for r in st.session_state.saved_routes):
                    st.session_state.saved_routes.insert(0, bookmark_entry)
                    st.toast("Route saved to Bookmarks!")

        map_col, info_col = st.columns([1.4, 1.0], gap="large")

        with map_col:
            leg_col, view_col = st.columns([3.4, 1.8])
            with leg_col:
                st.caption("🟧 Start   🟩 End   🟧 Chosen Path   🩷 Stairs   🧍 Walker")
            with view_col:
                map_view = st.radio(
                    "Map View",
                    ["2D Map", "3D View"],
                    horizontal=True,
                    label_visibility="collapsed",
                )

            map_placeholder = st.empty()

            b_start, b_stop, b_slider = st.columns([1.15, 1.05, 3.2])
            with b_start:
                if st.button("▶ Walk", use_container_width=True):
                    st.session_state.walk_running = True
            with b_stop:
                if st.button("⏹ Stop", use_container_width=True):
                    st.session_state.walk_running = False
            with b_slider:
                manual_pos = st.slider(
                    "Walk Along Path",
                    0.0,
                    1.0,
                    float(st.session_state.walk_pos),
                    0.02,
                    label_visibility="collapsed",
                )
                if not st.session_state.walk_running:
                    st.session_state.walk_pos = manual_pos

            def render_selected_view(prog_val):
                if map_view == "3D View":
                    map_placeholder.plotly_chart(
                        draw_3d_campus(data, full_path, accessible_only, prog_val, theme_mode),
                        use_container_width=True,
                    )
                else:
                    map_placeholder.pyplot(
                        draw_spacious_map(data, full_path, accessible_only, prog_val, theme_mode),
                        use_container_width=True,
                    )

            if st.session_state.walk_running and len(full_path) > 1:
                steps = 25
                start_step = int(st.session_state.walk_pos * steps)
                for s in range(start_step, steps + 1):
                    if not st.session_state.walk_running:
                        break
                    prog = s / steps
                    st.session_state.walk_pos = prog
                    render_selected_view(prog)
                    time.sleep(0.09)
                st.session_state.walk_running = False
            else:
                render_selected_view(st.session_state.walk_pos)

        with info_col:
            tab_steps, tab_saved, tab_places = st.tabs(["Tour Steps", "Saved & Share Card", "Place List"])

            with tab_steps:
                if not legs:
                    st.write("You are already at your destination.")
                else:
                    for idx, leg in enumerate(legs, start=1):
                        step_kind = "Step-free path" if leg["accessible"] else "Has stairs"
                        leg_time = format_walk_time(leg["distance"], walk_speed)
                        st.markdown(
                            f'<div class="step-row">'
                            f'<strong>{idx}. {leg["from_name"]} → {leg["to_name"]}</strong> ({leg["distance"]} m • {leg_time})'
                            f'<div class="step-sub">{leg["path_type"]} • {step_kind}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

            with tab_saved:
                st.markdown("**Copyable Itinerary Card**")
                step_lines = [
                    f"  {i}. {leg['from_name']} -> {leg['to_name']} ({leg['distance']} m)"
                    for i, leg in enumerate(legs, start=1)
                ]
                share_card = (
                    f"Alliance University — Campus Tour Itinerary\n"
                    f"From: {start_label}\n"
                    f"To: {end_label}\n"
                    f"Pace: {pace_label} | Step-Free: {'Yes' if accessible_only else 'No'}\n"
                    f"Total: {total_dist} m ({walk_time_str})\n"
                    f"Route: {format_path(nodes_by_id, full_path)}\n"
                    f"Steps:\n" + "\n".join(step_lines)
                )
                st.code(share_card, language="text")

                st.download_button(
                    "Download Route (.txt)",
                    data=share_card,
                    file_name="alliance_campus_tour.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

                st.divider()
                st.markdown("**Bookmarked Routes**")
                if not st.session_state.saved_routes:
                    st.caption("Click **⭐ Bookmark Route** above to save routes for quick access.")
                else:
                    for b_idx, item in enumerate(st.session_state.saved_routes):
                        r_col1, r_col2 = st.columns([3.2, 1.2])
                        with r_col1:
                            st.markdown(f"**{item['title']}** ({item['distance']} m • {item['walk_time']})")
                            st.caption(item["path_str"])
                        with r_col2:
                            if st.button("Load", key=f"load_bm_{b_idx}", use_container_width=True):
                                st.session_state.start_idx = item["start_idx"]
                                st.session_state.end_idx = item["end_idx"]
                                st.session_state.walk_pos = 0.0
                                st.rerun()

            with tab_places:
                st.dataframe(data["nodes"], use_container_width=True, hide_index=True)