# Project Concept: AI Assisted Bike Fit Checker

## 1. Project Summary

This project is a web based bike fit analysis tool for cyclists who want a simple, practical way to evaluate their riding position using a side view video recorded on an indoor trainer.

The goal is not to build a full professional bike fitting platform at the beginning. The first version should be a focused MVP that can:

1. Accept a side view cycling video.
2. Detect body landmarks using a pre trained pose estimation model.
3. Calculate key body angles.
4. Compare those angles against configurable fit ranges.
5. Generate simple, cautious recommendations.
6. Allow the user to make a small adjustment and compare a second recording against the first one.

The project is built for learning, experimentation, and personal use first. It may become public later, but marketing, monetization, and growth are not part of the current scope.

## 2. Main Goal

The main goal is to build a working MVP that helps a cyclist understand whether their position looks obviously wrong or reasonable based on simple side view measurements.

The app should answer questions like:

- Does the saddle look too low or too high?
- Is the hip angle too closed in an aero position?
- Does the rider look too stretched?
- Is the elbow angle reasonable?
- Did the position improve after a small adjustment?

The app should not claim to replace a professional bike fitter.

## 3. What The MVP Should Do

The first usable version should support this flow:

1. The user reads clear video recording instructions.
2. The user uploads a side view video of themselves riding on an indoor trainer.
3. The backend extracts candidate frames from the video.
4. The app shows the candidate frames to the user.
5. The user manually selects key frames:
   - bottom pedal position
   - top pedal position
   - stable riding position
6. The app detects body landmarks on those frames.
7. The app calculates fit related angles.
8. The app displays:
   - selected frame with skeleton overlay
   - calculated measurements
   - simple fit status
   - cautious recommendations
9. The user can upload another video after making an adjustment.
10. The app compares before and after measurements.

## 4. What The MVP Should Not Do

The MVP should not attempt to solve every bike fitting problem.

Out of scope for the first version:

- professional medical or injury diagnosis
- exact saddle height calculation in millimeters
- automatic cleat fitting
- front view analysis
- knee tracking from the front
- saddle pressure analysis
- full body asymmetry analysis
- automatic bike component detection
- fitting multiple riders in one video
- outdoor riding video analysis
- real time mobile app analysis
- paid plans or billing
- advanced AI generated coaching reports

The MVP should stay narrow and reliable rather than large and vague.

## 5. Target User

The initial target user is a technically comfortable cyclist who:

- owns an indoor trainer
- can record a stable side view video
- understands that the tool gives basic guidance, not a professional diagnosis
- is willing to make small position changes and record again
- wants to learn from the fitting process

The product can later become easier for casual users, but the first version can assume the user is patient enough to follow instructions.

## 6. Video Recording Rules

The app should include clear recording instructions before upload.

Recommended setup:

- Record from the side of the bike.
- Place the camera approximately at saddle or hip height.
- Keep the camera around 2 to 3 meters away from the bike.
- Keep the camera perpendicular to the bike.
- Use a stable tripod or fixed support.
- Make sure the whole rider and the whole bike are visible.
- Use good lighting.
- Wear fitted clothing so joints are easier to detect.
- Use the same shoes and pedals normally used for cycling.
- Ride on an indoor trainer.
- Record 20 to 30 seconds of stable pedaling.
- Use a normal cadence.
- Ride in the position being analyzed:
  - road position on the hoods
  - aero position on the aero bars

Bad input should be rejected or flagged when possible.

Examples of bad input:

- camera too high or too low
- camera angled from the front or rear
- rider partly outside the frame
- poor lighting
- loose clothing hiding joints
- unstable phone footage
- outdoor footage
- multiple people in the frame

## 7. Core Measurements

The first version should focus on a small set of side view measurements.

### Knee angle at bottom pedal position

Points used:

- hip
- knee
- ankle

Purpose:

- basic saddle height assessment

### Hip angle at top pedal position

Points used:

- shoulder
- hip
- knee

Purpose:

- checking whether the rider is too closed, especially in aero position

### Torso angle

Points used:

- hip
- shoulder

Purpose:

- assessing how aggressive or upright the position is

### Shoulder angle

Points used:

- hip or torso reference
- shoulder
- elbow

Purpose:

- assessing reach and cockpit position

### Elbow angle

Points used:

- shoulder
- elbow
- wrist

Purpose:

- checking arm position in road or aero setup

## 8. Recommendation Philosophy

Recommendations should be conservative and written as suggestions, not commands.

Good recommendation style:

- "Your knee angle may suggest that the saddle is slightly too low."
- "Try raising the saddle by 3 to 5 mm and record another video."
- "Your hip angle looks quite closed in the aero position. Consider a less aggressive position if breathing or power feels limited."

Bad recommendation style:

- "Your saddle is definitely wrong."
- "Raise your saddle by exactly 12 mm."
- "This position will cause injury."
- "This replaces a professional bike fit."

The tool should encourage small changes and retesting.

## 9. Product Principles

### Keep the scope narrow

The first version should analyze only side view trainer videos. A narrow product that works is better than a broad product that gives random results.

### Prefer transparency over fake intelligence

The app should show the actual frame, detected points, calculated angles, and reasoning behind each recommendation.

### Make manual steps acceptable

Manual frame selection is fine for the MVP. It reduces technical complexity and improves reliability.

### Avoid overclaiming

The app should describe itself as an assisted bike fit checker, not as a professional bike fitter.

### Make iteration central

The most useful feature is not one single result. The useful workflow is:

1. record
2. measure
3. adjust slightly
4. record again
5. compare

## 10. Success Criteria For The MVP

The MVP is successful if:

- a user can upload a side view video
- the app extracts usable frames
- the user can select key frames manually
- body landmarks are detected on selected frames
- the app calculates basic angles
- the app shows a visual overlay
- the app generates understandable recommendations
- the user can compare before and after recordings
- the full flow works without manual developer intervention

## 11. Future Possibilities

After the MVP works, future versions may include:

- automatic detection of pedal positions
- front view analysis
- cleat related checks
- saddle setback estimation
- bike landmark detection
- browser based local analysis
- mobile first recording flow
- PDF reports
- fitter dashboard
- optional account system
- better personalized fit ranges
- discomfort tracking
- training position history

These should only be considered after the core side view workflow works reliably.
