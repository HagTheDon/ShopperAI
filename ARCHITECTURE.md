
---

# B) `ARCHITECTURE.md`

```md
# Architecture

## High-Level Design
This project implements an **agentic workflow in a single file (`agent.py`)** using Google ADK.  
While the code is consolidated, it clearly follows **planner / executor / memory** concepts through structure, comments, and state management.

The system uses:
- Google ADK for agent execution and web UI
- Gemini API for reasoning, image generation, and video generation
- ADK artifacts for persistent outputs (images and videos)

---

## System Diagram (ASCII)

User
  |
  v
ADK Web UI
  |
  v
root_agent (Gemini-powered orchestration)
  |
  |-- Planner (conceptual, inside agent.py)
  |     - Determines next step based on current stage
  |
  |-- Executor (conceptual, inside agent.py)
  |     - Executes tools and handles results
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

---

## Planner / Executor / Memory (Conceptual Mapping)

### Planner (inside `agent.py`)
- Encoded in the agent’s instruction prompt and comments.
- Uses a **stage-based workflow** to determine the next action.
- Example stages:
  - `products_shown`
  - `tryon_ready`
  - `video_generating`
  - `video_ready`

### Executor (inside `agent.py`)
- Implemented via tool functions.
- The agent selects and executes tools based on the current stage and user input.
- Each tool performs a clearly scoped action (search, image generation, video generation).

### Memory (inside `agent.py`)
- Implemented using `tool_context.state`.
- Stores:
  - Selected products
  - Artifact identifiers
  - Current workflow stage

No external database is required for this demo.

---

## Tool Integrations

### Product Search
- Tool: `search_products`
- Uses SerpAPI (Google Shopping) when available.
- Falls back to mock products if no API key is provided.
- Downloads product images and saves them as artifacts.

### User Image Loader
- Tool: `load_user_image_from_env`
- Reads a direct public image URL from `USER_IMAGE`.
- Downloads and stores the image as an artifact.
- This avoids reliance on browser-based file uploads.

### Try-On Image Generator
- Tool: `generate_tryon_images`
- Uses Gemini image model.
- Inputs: user image + product image.
- Outputs: realistic try-on images as artifacts.

### Video Generator
- Tool: `generate_video_from_tryon`
- Uses Veo (Gemini API).
- Accepts a selected try-on image.
- Polls asynchronously and stores the final video as an artifact.

---

## Logging & Observability

### Video Generation Progress
- While waiting for Veo, the agent logs:
  - Start of generation
  - Periodic “Generating video… Xs elapsed” messages
- This provides transparency during long-running operations.

### ADK Debug & Trace
- When running locally, ADK debug/trace endpoints can be used to inspect:
  - Tool call sequence
  - State changes
  - Artifact creation
