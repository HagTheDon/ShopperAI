# Explanation

This document explains **how the ShopperAI agent reasons**, **why the workflow is structured the way it is**, and **what design tradeoffs were made** to prioritize reliability, clarity, and demo-readiness.

---

## Reasoning Model

The agent uses a **deterministic, stage-based reasoning model** rather than an open-ended conversational loop.

Instead of continuously “thinking aloud,” the workflow progresses through **explicit, predefined stages**:

1. Load user image from environment
2. Ask for product request
3. Retrieve and display products
4. Offer try-on
5. Generate try-on images
6. Ask the user to select one
7. Generate a short video
8. Conclude and offer the next purchase

### Why this matters

* Ensures **all required inputs exist** before advancing
* Prevents premature or invalid tool calls
* Makes the agent’s behavior **predictable and reproducible**
* Reduces hallucinations and unnecessary API usage

This approach is especially important for **agentic demos**, where correctness and explainability matter more than open-ended creativity.

---

## Stage Machine

The agent’s current workflow stage is stored in:

```
tool_context.state["shop:stage"]
```

### Typical Transitions

* `products_shown` → `tryon_ready`
* `tryon_ready` → `video_generating`
* `video_generating` → `video_ready`

### Why a stage machine?

* Makes reasoning **explicit rather than implicit**
* Enables easy debugging and auditing
* Allows developers to trace *why* a specific tool was called
* Prevents accidental re-execution of expensive operations

This structure turns the agent into a **finite state machine**, which is easier to reason about than a free-form prompt loop.

---

## Planning Style

Planning is **explicit, deterministic, and constrained**.

Key characteristics:

* No free-form ReAct loops
* No speculative or exploratory tool calls
* Tools are only invoked when the workflow reaches the appropriate stage

### Why this planning approach works

* Improves **reliability** in multi-step workflows
* Makes outcomes **consistent across runs**
* Simplifies code review and judging in hackathon settings
* Reduces cognitive overhead for readers of the code

The agent plans *what to do next* based on state, not on improvisation.

---

## Memory Usage

All memory is **session-scoped** and stored in `tool_context.state`.

### Key Memory Fields

* `shop:user_photo_artifact`
* `shop:products`
* `shop:tryon_images`
* `shop:video_artifact`
* `shop:stage`

### Why this memory model is sufficient

* Maintains continuity across user interactions
* Avoids external databases or services
* Keeps the demo fully self-contained
* Aligns with ADK’s artifact-centric design

For this use case, external persistence would add complexity without meaningful benefit.

---

## Tool Integration Logic

Each tool is designed to perform **one clearly scoped responsibility**, making the agent easier to reason about and extend.

---

### User Image Loader

* Ensures the agent always has a valid user image before proceeding
* Uses a **direct public URL** to avoid browser file uploads

**Why this matters:**

* Eliminates UI complexity
* Makes the demo environment reproducible
* Keeps focus on agent reasoning, not file handling

---

### Product Search

* Retrieves **exactly three products**
* Stores product metadata and images for downstream steps

**Why limit to three products?**

* Keeps the decision space manageable
* Reduces cognitive load for the user
* Makes stage transitions predictable

---

### Try-On Image Generation

* Combines user image and product image in a single Gemini call
* Prompt instructions emphasize:

  * Identity preservation
  * Visual realism
  * Consistent pose and proportions

**Why this approach works:**

* Fewer model calls
* Lower latency
* Easier artifact tracking

---

### Video Generation

* Converts a selected try-on image into a short video
* Runs asynchronously
* Logs progress until completion

**Why asynchronous execution is important:**

* Video generation is slow and variable
* Keeps the UI responsive
* Provides transparency during long-running operations

---

## Limitations

This demo intentionally trades completeness for clarity.

Known limitations include:

* Product relevance depends on SerpAPI results (or mock data)
* Try-on realism depends on image quality and angle
* Video generation time varies with system load
* Identity preservation is **prompt-based**, not biometric

These constraints are acceptable for a demo and clearly highlight areas for future improvement.

---

## Design Rationale

The single-file design was chosen intentionally to:

* Make agent logic easy to follow end-to-end
* Emphasize **agentic reasoning and orchestration**
* Reduce boilerplate and infrastructure noise
* Serve as an educational reference for ADK-based agents

This project prioritizes **clarity over scale**, making it ideal for demonstrations, experimentation, and learning.
