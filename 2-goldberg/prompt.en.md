# Physics Test - The Hamster Wake-Up Machine

Build a browser-based **Rube Goldberg machine** whose only purpose is to wake up a sleeping hamster in the most ridiculous way possible.

A small hamster is sleeping in a tiny bed on one side of the screen. When the user presses **Start**, a ball is released on the other side and triggers a long chain reaction that travels across the whole scene. The final event of the chain must **ring a bell** next to the hamster. The bell rings with a sound, the hamster wakes up with a visible reaction, and the screen celebrates.

Requirements:

- The chain reaction must be driven by **real physics simulation** (gravity, collisions, momentum), not by scripted or keyframed animation that only pretends to be physics.
- Include at least **8 clearly different stages**, for example: rolling balls, ramps, falling dominoes, a seesaw or lever, a pendulum, a pulley or counterweight, a spring or catapult, a conveyor, a funnel, a fan, a bouncing object. Choose and design them yourself.
- The machine must work **reliably every time** Start is pressed, not only on a lucky run.
- Provide **Start** and **Reset** controls. Reset returns everything to its exact initial position.
- The camera or view should make it easy to follow the action as it moves across the scene.
- Add satisfying feedback: sounds for impacts, small particles, a highlight on the stage that is currently active.
- The hamster and the machine should have a cohesive, charming visual style, like a playful cartoon workshop, not grey debug shapes.
- Deliver one `index.html` that runs from a simple local HTTP server. You may use a physics or rendering library from a public CDN.

All design, stage choice, layout, visual style and technical decisions are yours.

Do not ask questions. Build it, run it, and verify by triggering the machine **at least 5 times in a row** that the bell rings every time. Fix anything that fails before you finish.
