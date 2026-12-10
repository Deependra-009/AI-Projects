# Animated ASCII Portrait

Turn a photo into an animated portrait made from ASCII characters. The project runs in your
browser, and your photo stays on your computer.

## Run it

1. Open `index.html` in a web browser.
2. Choose a photo, or drop one onto the page.
3. Click **Start creating**.
4. To enable blinking and eye tracking, press **C** and click the left eye, right eye, and chin.

No installation or server is needed.

## Controls

- Move the mouse to move the eyes and create a soft light effect.
- Click to create a ripple.
- Press **C** to set the eye and face positions.
- Press **D** to show the position guides.
- Press **T** to switch between dark and light themes.
- Press **S** to save the current frame as a PNG.
- Press **R** to replay the animation.
- Press **Esc** to cancel setup.

## Use your photo automatically

To have the page open with your photo already loaded, run this command from the project folder:

```bash
node tools/embed-photo.js path/to/your-photo.jpg
```

This creates `my-portrait.js`, which contains your photo. Keep that file private if you do not
want to share the photo.