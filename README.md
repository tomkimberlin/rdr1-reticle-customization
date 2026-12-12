# Reticle preview for Red Dead Redemption 1

**Standalone browser demo.** This branch contains the drawing code and controls for an interactive example. It does not install or update a mod. There is no v1.2 game release here.

## Try it offline

1. On the `standalone-reticle-demo` branch, choose **Code → Download ZIP**.
2. Extract the folder and open `index.html` in a browser with JavaScript enabled. Keep the files together.
3. Try **Classic** to adjust thickness and gap. Switch back to **Dot** to compare the same color, size, opacity and outline.

Use Tab to move between controls, arrow keys to change a selection or slider, and Space to toggle a checkbox. **Restore defaults** resets the reticle and keeps your reference view.

## Reading the preview

The landscape is an original vector illustration. The reticle is drawn on a transparent canvas. **4K** doubles the sample dimensions relative to **1080p**. Turn off **Enlarge** to see the sample at its base CSS size. Nearby settings can share a pixel boundary.

This is an illustration of visibility and contrast. Browser zoom, screen density and in-game rendering can all affect the result. The demo has no connection to the game, reads no game files and saves no preferences.

## Source

- [reticle.js](reticle.js) draws the dot and four-arm crosshair.
- [controls.js](controls.js) reads the controls and updates the sample.
- [index.html](index.html) and [style.css](style.css) contain the landscape, layout and native browser controls.

No build tools, external assets or server are required. This independent demo is unaffiliated with Rockstar Games or Take-Two Interactive.
