# MVP Scope And User Flow

## Purpose

This document defines the exact MVP scope for the bike fit analyzer project.

The goal is to build a simple web app that analyzes a side-view cycling video recorded on a trainer, detects body landmarks, calculates basic fit-related angles, and produces cautious fitting recommendations.

This is a personal fun project first. It is not meant to be a polished commercial product at this stage. The main priority is to build a working, understandable MVP that can later be improved.

## MVP Goal

Build a web application where a user can:

1. Read recording instructions.
2. Upload a side-view cycling video.
3. Select bike type: road or triathlon/aero.
4. Select key video frames manually.
5. Run pose analysis.
6. See body landmark overlay.
7. See calculated fit angles.
8. Receive basic fitting recommendations.
9. Upload another video and compare before/after results.

## MVP Core Assumption

The MVP does not try to fully automate professional bike fitting.

It only provides a basic side-view position check using pose estimation and rule-based recommendations.

## In Scope

### Video Input

The app accepts one cycling video recorded from the side.

Requirements:

- Rider is on an indoor trainer.
- Camera is placed from the side.
- Camera is approximately at saddle or hip height.
- Camera is approximately 2 to 3 meters away.
- Full rider and bike are visible.
- Rider wears normal cycling shoes.
- Rider uses normal target position.
- Video is around 20 to 30 seconds.
- 1080p and 30 fps is enough.

### Supported Bike Types

MVP supports two modes:

- Road
- Triathlon / Aero

### Supported Analysis

MVP calculates:

- Knee angle at bottom pedal position.
- Hip angle at top pedal position.
- Torso angle in stable riding position.
- Shoulder angle in stable riding position.
- Elbow angle in stable riding position.

### Supported Recommendations

MVP generates cautious recommendations for:

- Saddle height.
- Possible hip closure.
- Reach/cockpit position.
- Aero/road aggressiveness.
- Elbow position.

### Manual Frame Selection

The user manually selects:

- Bottom pedal frame.
- Top pedal frame.
- Stable riding position frame.

This is intentional. Fully automatic pedal phase detection is not part of the first MVP.

### Before / After Comparison

The user can create a second analysis and compare measurements.

Example:

- Before knee angle: 134 degrees.
- After knee angle: 143 degrees.
- Change: +9 degrees.

## Out Of Scope

The MVP does not include:

- Front-view analysis.
- Cleat fitting.
- Saddle setback in millimeters.
- Saddle pressure analysis.
- Pain diagnosis.
- Medical advice.
- Automatic bike part detection.
- Automatic crank/pedal detection.
- Outdoor riding analysis.
- Multi-rider detection.
- Real-time video analysis.
- Mobile app.
- Paid plans.
- Marketing pages.
- Fitter dashboard.
- Machine learning model training.
- LLM-based biomechanical decisions.

## User Flow

### 1. Home Page

The user sees a simple explanation:

Upload a side-view cycling video from a trainer and receive basic bike fit measurements and suggestions.

Primary action:

- Start analysis.

### 2. Recording Instructions Page

The user sees a checklist:

- Place camera from the side.
- Set camera at saddle or hip height.
- Keep camera 2 to 3 meters away.
- Keep full body and full bike visible.
- Use a stable phone mount or tripod.
- Use good lighting.
- Wear tight cycling clothes if possible.
- Ride at a stable cadence.
- Hold target position for at least 10 seconds.
- Record 20 to 30 seconds.

The user confirms that the video follows the instructions.

### 3. Upload Page

The user provides:

- Video file.
- Bike type: Road or Triathlon / Aero.
- Goal: Comfort, Balanced, or Performance.
- Optional notes.

The app uploads the video and creates a fit session.

### 4. Frame Extraction Page

The app extracts candidate frames from the video.

The user sees thumbnails from the video.

The user selects:

- Bottom pedal frame: leg close to maximum extension.
- Top pedal frame: knee close to highest point.
- Stable frame: rider holding normal target position.

### 5. Analysis Step

The backend runs pose estimation on selected frames.

The app calculates measurements.

The app stores:

- Selected frame timestamps.
- Pose landmarks.
- Calculated angles.
- Generated recommendations.

### 6. Report Page

The user sees:

- Summary.
- Selected frames with landmark overlay.
- Angle measurements.
- Recommendation cards.
- Confidence warnings if detection quality is low.
- Suggested next adjustment.
- Option to record again.

### 7. Before / After Page

If the user records again after adjustment, the app compares:

- Previous measurements.
- New measurements.
- Difference.
- Whether the change moved the position closer to target ranges.

## MVP Success Criteria

The MVP is successful when:

1. A user can upload a valid side-view video.
2. The backend extracts frames.
3. The user can manually select key frames.
4. MediaPipe detects body landmarks.
5. The app calculates basic angles.
6. The app displays an overlay.
7. The app generates basic recommendations.
8. The user can repeat the process and compare before/after.

## Non-Functional Requirements

### Simplicity

The app should be easy to run locally.

### Privacy

Videos should be treated as private user data.

For local MVP, videos can be stored locally.

For deployed MVP, video deletion should be supported.

### Reliability

If pose detection confidence is low, the app should warn the user instead of producing confident recommendations.

### Honesty

The app must not claim to replace a professional bike fitter.

## Recommended MVP Disclaimer

This tool provides basic bike fit measurements from a side-view video. It is not a professional bike fit, medical diagnosis, or injury prevention guarantee. Use recommendations cautiously and make small adjustments only.
