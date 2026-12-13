# Vision Test - Mini-Golf From a Hand Drawing

The attached photo `hole.jpg` is a **hand-drawn mini-golf hole** on a sheet of paper. The drawing is the level design. A small hand-drawn legend in the corner of the sheet explains what each symbol means.

Turn this drawing into a **playable mini-golf game** in the browser.

Requirements:

- **Faithful layout.** The course must match the drawing: the overall shape, the position of the start, the hole, every wall and every obstacle. Proportions and positions matter more than straight lines. Do not invent a different course and do not drop elements you can see on the paper.
- **Every symbol works.** Each element from the legend must have its matching gameplay behavior (for example: water resets the ball, sand slows it down, a ramp launches or accelerates it, moving obstacles actually move and block the ball). If something on the drawing is ambiguous, choose the most fun reasonable interpretation.
- **Real ball physics.** Aim and shoot with the mouse (drag to set direction and power). The ball rolls, slows down with friction and bounces off walls believably.
- **Game flow.** Stroke counter, a par value you choose for this hole, a hole-in-one / success celebration, and a restart.
- **Own visual style.** Render the course as a polished game in your own art style. Do **not** use the photo as the background or as a texture during normal play.
- **Overlay check.** Pressing the **O** key toggles the original photo as a semi-transparent overlay on top of the course, aligned to the same area, so anyone can compare the game with the drawing. This is the only place the photo may appear.
- Deliver one `index.html` (plus `hole.jpg` next to it) that runs from a simple local HTTP server.

Art style, par, sounds, effects and all technical decisions are yours.

Do not ask questions. Build it, then verify it yourself: play the hole until the ball goes in, test every obstacle, and use the overlay to check that the layout matches the drawing before finishing.
