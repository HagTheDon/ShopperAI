# Architecture

This document describes the internal architecture and execution model of **ShopperAI**.

The application implements an **agentic workflow in a single file (`agent.py`)** using **Google ADK**.
Although the implementation is consolidated, it clearly follows **Planner / Executor / Memory** design principles through structure, comments, and explicit state management.

---

## High-Level Design

The system is built around a single **Gemini-powered root agent** orchestrated by Google ADK.

Core components include:

* **Google ADK**

  * Agent execution
  * Tool orchestration
  * Local web UI
* **Gemini API**

  * Reasoning and decision making
  * Image generation (try-on)
  * Video generation
* **ADK Artifacts**

  * Persistent storage for images and videos generated during execution

No external database or backend services are required for the demo.

---

## System Diagram (ASCII)

```
User
  |
  v
ADK Web UI
  |
  v
root_agent (Gemini-powered orchestration)
  |
  |-- Planner (conceptual, inside agent.py)
  |     - Determines next step based on workflow stage
  |
  |-- Executor (conceptual, inside agent.py)
  |     - Executes tools and processes results
  |
  |-- Tools
  |     - search_products (SerpAPI / mock)
  |     - load_user_image_from_env (ImgBB URL)
  |     - generate_tryon_images (Gemini image model)
  |     - generate_video_from_tryon (Veo)
  |
  |-- Memory
  |     - ADK tool_context.state
  |
  v
Artifacts Store (ADK)
  - User image
  - Product images
  - Try-on images
  - Generated video
```

---

## Planner / Executor / Memory Mapping

Although implemented in a single file, responsibilities are cleanly separated conceptually.

---

### Planner (inside `agent.py`)

* Encoded via:

  * Agent instruction prompt
  * Inline comments
  * Explicit workflow stages
* Uses a **stage-based workflow** to decide the next action.

Example stages:

* `products_shown`
* `tryon_ready`
* `video_generating`
* `video_ready`

The planner determines *what happens next*, not *how it happens*.

---

### Executor (inside `agent.py`)

* Implemented through **tool functions**.
* The agent:

  * Selects a tool
  * Executes it
  * Interprets the result
* Each tool performs a **single, clearly scoped action**, such as:

  * Searching products
  * Loading images
  * Generating try-on images
  * Generating videos

---

### Memory (inside `agent.py`)

* Implemented using `tool_context.state`.
* Stores:

  * Selected products
  * Artifact identifiers
  * Current workflow stage

Memory is ephemeral and scoped to the session.
No external persistence layer is required for this demo.

---

## Tool Integrations

### Product Search

* **Tool:** `search_products`
* Uses **SerpAPI (Google Shopping)** when an API key is available.
* Automatically falls back to **mock product data** if no key is provided.
* Downloads product images and stores them as ADK artifacts.

---

### User Image Loader

* **Tool:** `load_user_image_from_env`
* Reads a direct public image URL from `USER_IMAGE`.
* Downloads and stores the image as an artifact.
* Avoids reliance on browser-based file uploads.

---

### Try-On Image Generator

* **Tool:** `generate_tryon_images`
* Uses a **Gemini image model**.
* Inputs:

  * User image
  * Selected product image
* Outputs:

  * Realistic try-on images stored as artifacts.

---

### Video Generator

* **Tool:** `generate_video_from_tryon`
* Uses **Veo (Gemini API)**.
* Accepts a selected try-on image.
* Runs asynchronously:

  * Polls generation status
  * Stores the final video as an artifact upon completion

---

## Logging & Observability

### Video Generation Progress

While waiting for Veo, the agent logs:

* Start of video generation
* Periodic status updates

  * Example: `Generating video… 12s elapsed`

This provides transparency during long-running operations.

---

### ADK Debug & Trace

When running locally, ADK debug and trace endpoints can be used to inspect:

* Tool call sequences
* State transitions
* Artifact creation and lifecycle

This makes the system easy to debug, reason about, and extend.
