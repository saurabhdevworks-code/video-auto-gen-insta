# Givemotion User Guide 🎬

Welcome to **Givemotion**! This guide walks you through everything you need to know from a user's perspective to build, preview, and render high-quality motion graphics and videos using plain HTML, CSS, and JavaScript.

---

## 1. What is Givemotion?

Givemotion turns standard web code into smooth, professional videos.
Instead of complicated video editing software or heavy timeline applications, you build your video layout with HTML & CSS, and Givemotion renders it frame-by-frame with pixel perfection.

- **Deterministic:** The exact same code produces the exact same video every time.
- **Web Standards:** Use modern CSS (Flexbox, Grid, CSS animations, SVG, custom fonts).
- **Fast Interactive Dev Studio:** Scrub through frames, play, pause, and inspect in real-time in your browser.
- **Zero Runtime Dependencies:** Powered entirely by Node.js built-ins and headless Chrome.

---

## 2. Prerequisites & Setup

### Check System Status
From the repository root (`D:\sau\Other\VideoMakear\givemotion`), run:
```bash
node src/cli.js doctor
```

### Components:
1. **Node.js**: Requires Node 20+. *(Already installed: v24+)*
2. **Chrome Headless Shell**: Used for rendering frames. *(Already installed and detected)*
3. **FFmpeg**: Required to encode frames into `.mp4` video files.
   - If not installed, install it in PowerShell:
     ```powershell
     winget install Gyan.FFmpeg
     ```
   - Restart your terminal after installing so `ffmpeg` is available on your PATH.

---

## 3. Quick Start: Your First Video in 3 Steps

### Step 1: Open the Live Preview Studio
Start the interactive developer studio to see your video live:
```bash
node src/cli.js dev templates/starter/index.html --open
```
- This launches `http://127.0.0.1:4400/__gm/studio/?file=/templates/starter/index.html` in your browser.
- You can press **Space** to play/pause, drag the timeline scrubber to jump to any millisecond, or step frame-by-frame.
- When you edit and save the HTML/CSS file, the preview **automatically reloads**.

### Step 2: Render a Still Frame (Instant Test)
To verify your composition and inspect a specific moment as a PNG:
```bash
node src/cli.js still templates/starter/index.html -t 2.0 -o frame.png
```

### Step 3: Render the Final Video (.mp4)
Once FFmpeg is installed, render the full video:
```bash
node src/cli.js render templates/starter/index.html -o my-video.mp4
```

---

## 4. How Video Files Are Structured

Every Givemotion video is simply an HTML file. Here is the minimal structure:

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <!-- 1. Video dimensions, frame rate, and total duration -->
  <meta name="givemotion" content="1920x1080 30fps 10s">
  <title>My First Video</title>
  <style>
    body {
      margin: 0;
      background: #0f172a;
      color: #f8fafc;
      font-family: sans-serif;
    }
    .scene {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      height: 100vh;
    }
    h1 {
      font-size: 72px;
      margin: 0;
    }
  </style>
</head>
<body>
  <main>
    <!-- Scene 1: Visible from 0s to 5s -->
    <section class="scene" data-in="0" data-out="5" data-transition="push-up 0.6s">
      <h1 data-enter="fade 0.8s">Hello World</h1>
      <p data-enter="fade 0.8s" data-in="0.5">Built with Givemotion</p>
    </section>

    <!-- Scene 2: Visible from 4.4s to 10s -->
    <section class="scene" data-in="4.4" data-out="10">
      <h1 data-enter="zoom-in 0.6s">Scene Two</h1>
      <p>Clean, programmatic motion design.</p>
    </section>
  </main>
</body>
</html>
```

### Key Attributes
- **`<meta name="givemotion" content="WIDTHxHEIGHT FPS DURATION">`**  
  Defines video format (e.g., `1920x1080 30fps 10s` or vertical short `1080x1920 60fps 15s`).
- **`data-in="time"` & `data-out="time"`**  
  Controls when an element or scene appears and disappears (in seconds).
- **`data-enter="animation duration"` & `data-exit="animation duration"`**  
  Easily add entrance and exit transitions (`fade`, `zoom-in`, `slide-left`, `push-up`, etc.).
- **`data-transition="type duration"`**  
  Smooth scene-to-scene transitions.

---

## 5. Using Ready-Made Blocks

Givemotion includes 20+ customizable pre-built motion graphics blocks located in the [blocks/](file:///D:/sau/Other/VideoMakear/givemotion/blocks/) directory:

| Block File | What it does |
| :--- | :--- |
| `blocks/title-card.html` | High-impact intro and hero title animations |
| `blocks/bar-chart.html` | Animated bar graph with growing bars and numbers |
| `blocks/line-chart.html` | Smooth animated line chart with active data points |
| `blocks/code-window.html` | Syntax-highlighted code editor window with typing effect |
| `blocks/browser-window.html` | Mac-style browser frame mockup for website showcases |
| `blocks/captions.html` | Karaoke-style kinetic subtitles synced to audio |
| `blocks/quote.html` | Testimonial / customer quote card |
| `blocks/stat.html` | Large animated metric / counter card |
| `blocks/cursor.html` | Animated mouse pointer clicking UI elements |
| `blocks/end-card.html` | Outro card with call-to-action and social handles |

### How to Include a Block in Your Video
You can embed any block directly into your page using `<gm-include>`:

```html
<gm-include src="blocks/title-card.html"></gm-include>
```

Or run `node src/cli.js blocks` to see the full list of available blocks.

---

## 6. CLI Command Reference Cheat Sheet

| Task | Command |
| :--- | :--- |
| **Live Studio (Dev Server)** | `node src/cli.js dev <file.html> --open` |
| **Render Video (MP4)** | `node src/cli.js render <file.html> -o video.mp4` |
| **Render Video (WebM / GIF)** | `node src/cli.js render <file.html> -o video.webm` (or `.gif`) |
| **High Quality / 4K Scale** | `node src/cli.js render <file.html> --scale 2 -o 4k.mp4` |
| **Export Single Frame** | `node src/cli.js still <file.html> -t 3.5 -o frame.png` |
| **Snapshot Contact Sheet** | `node src/cli.js snapshot <file.html> -o snapshots/` |
| **Quality Audit / Checker** | `node src/cli.js check <file.html>` |
| **Timeline Inspection (JSON)** | `node src/cli.js inspect <file.html>` |
| **Detect Audio Beats** | `node src/cli.js audio music.mp3` |
| **Check System Diagnostics** | `node src/cli.js doctor` |

---

## 7. Quality Check & Reviewing Your Video

Givemotion comes with an automated visual linter that checks your video for common motion design mistakes before you export:

```bash
node src/cli.js check templates/starter/index.html
```

It automatically scans for:
- Overlapping text or clipped layout elements.
- Text that moves too fast without motion blur (strobing).
- Contrast / readability issues.
- Missing fonts or broken image assets.

---

## 8. Learning From Real Examples

Explore the [examples/](file:///D:/sau/Other/VideoMakear/givemotion/examples/) folder for complete, working projects:
- **Data Story:** [examples/data-story/index.html](file:///D:/sau/Other/VideoMakear/givemotion/examples/data-story/index.html) — complex animated charts and statistics.
- **Photosynthesis:** [examples/made-by-agents/photosynthesis/index.html](file:///D:/sau/Other/VideoMakear/givemotion/examples/made-by-agents/photosynthesis/index.html) — educational explainer with diagrams and step-by-step callouts.
- **Generative:** [examples/generative/index.html](file:///D:/sau/Other/VideoMakear/givemotion/examples/generative/index.html) — procedural canvas graphics and math curves.
- **Starter Template:** [templates/starter/index.html](file:///D:/sau/Other/VideoMakear/givemotion/templates/starter/index.html) — clean boilerplate to copy and start editing immediately.
