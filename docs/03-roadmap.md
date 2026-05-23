# Roadmap

## 1. MVP Strategy

The MVP should focus on one narrow workflow:

```txt
Side view trainer video → manual key frame selection → pose detection → angle calculation → basic recommendations → before and after comparison
```

Do not start with full automation.

Manual steps are acceptable in the MVP if they make the product more reliable and faster to build.

## 2. Phase 0: Project Setup

## Goal

Prepare the repository, basic structure, and development environment.

## Code tasks

- Create a monorepo or two separate repositories.
- Add frontend app with Next.js, TypeScript, Tailwind, and shadcn/ui.
- Add backend app with FastAPI.
- Add Docker Compose for PostgreSQL and optional Redis.
- Add basic environment variable handling.
- Add formatting and linting.
- Add README with local development instructions.

## Manual tasks

- Decide repository structure:
  - monorepo
  - separate frontend and backend repos
- Create GitHub repository.
- Decide project name.
- Install local dependencies:
  - Node.js
  - pnpm
  - Python
  - ffmpeg
  - Docker
- Create `.env.example` files for frontend and backend.

## Output

A clean project skeleton that can run locally.

## 3. Phase 1: Local Computer Vision Prototype

## Goal

Prove that MediaPipe can detect body landmarks from cycling video frames.

## Code tasks

- Create a Python script that loads a local video.
- Extract frames using OpenCV or ffmpeg.
- Run MediaPipe Pose Landmarker on selected frames.
- Draw detected skeleton on the frames.
- Save output images locally.
- Print detected landmarks and confidence scores.

## Manual tasks

- Record test videos:
  - side view
  - camera at saddle or hip height
  - 2 to 3 meters away
  - indoor trainer
  - fitted clothing
  - good lighting
- Create a folder of good and bad sample videos.
- Manually review output images and note detection issues.

## Output

A local script that can turn a cycling video into frames with body landmark overlays.

## Done criteria

- hip, knee, ankle, shoulder, elbow, and wrist are detected correctly in most good input frames
- poor input videos show visible detection problems
- you understand the minimum recording quality required

## 4. Phase 2: Angle Calculation Engine

## Goal

Convert body landmarks into fit related measurements.

## Code tasks

- Implement angle calculation from three points.
- Calculate knee angle at bottom pedal position.
- Calculate hip angle at top pedal position.
- Calculate torso angle.
- Calculate shoulder angle.
- Calculate elbow angle.
- Return results as JSON.
- Add unit tests for angle calculation.
- Add debug output for landmark quality.

## Manual tasks

- Manually select a few representative frames from test videos:
  - bottom pedal position
  - top pedal position
  - stable riding position
- Compare calculated angles visually with the overlay.
- Adjust point selection if measurements look obviously wrong.

## Output

A Python module that accepts landmarks and returns fit measurements.

## Done criteria

- angle calculation works on static test points
- real video frames produce plausible numbers
- bad landmark confidence can be detected and flagged

## 5. Phase 3: Backend API Prototype

## Goal

Expose the analysis workflow through a FastAPI backend.

## Code tasks

- Create FastAPI project structure.
- Add endpoint for creating a fit session.
- Add endpoint for uploading a video.
- Store uploaded videos locally.
- Add endpoint for extracting candidate frames.
- Add endpoint for selecting key frames.
- Add endpoint for running analysis.
- Add endpoint for getting the report.
- Add Pydantic schemas.
- Add basic error handling.
- Add file size and file type validation.

## Manual tasks

- Decide maximum video length for MVP.
- Decide maximum upload size for MVP.
- Decide supported video formats.
- Test upload using Postman, Insomnia, or curl.

## Output

A backend that can receive a video, extract frames, analyze selected frames, and return JSON results.

## Done criteria

- API works without the frontend
- a test video can be processed end to end
- invalid uploads are rejected safely

## 6. Phase 4: Frontend Upload Flow

## Goal

Build the first usable web flow.

## Code tasks

- Create setup instructions page.
- Add recording checklist.
- Add video upload component.
- Add bike type selector:
  - road
  - triathlon aero
- Add fit goal selector:
  - comfort
  - balanced
  - performance
- Send video to backend.
- Show upload and processing states.
- Show errors clearly.

## Manual tasks

- Write final recording instructions.
- Prepare example screenshots or sample images:
  - good camera setup
  - bad camera angle
  - rider too far or too close
- Decide whether the user must accept a disclaimer before upload.

## Output

A frontend page where the user can create a session and upload a video.

## Done criteria

- user can upload a video from the browser
- backend receives and stores the video
- user sees understandable progress and errors

## 7. Phase 5: Manual Frame Selection

## Goal

Let the user select the most important frames manually.

## Code tasks

- Display extracted candidate frames as thumbnails.
- Let user select:
  - bottom pedal position
  - top pedal position
  - stable riding position
- Validate that all required frames are selected.
- Send selected frame IDs to backend.
- Store selected frame types.
- Add UI hints explaining what each frame should show.

## Manual tasks

- Decide how many frames to extract from each video.
- Decide whether frames should be extracted evenly or from the most stable section.
- Create examples of correct frame choices.

## Output

The user can guide the analysis instead of relying on unreliable full automation.

## Done criteria

- user can select key frames without developer help
- backend receives selected frames correctly
- selected frames can be analyzed

## 8. Phase 6: Report And Overlay

## Goal

Show the analysis in a useful visual format.

## Code tasks

- Generate or display skeleton overlay on selected frames.
- Show calculated measurements.
- Show measurement status:
  - low
  - okay
  - high
  - uncertain
- Show recommendations.
- Show warnings for poor landmark confidence.
- Add basic responsive layout.

## Manual tasks

- Decide exact wording for recommendations.
- Decide which measurements are shown to the user.
- Decide which debug information is hidden or shown.
- Review reports from several test videos and check whether they make sense.

## Output

A readable report page with visual feedback.

## Done criteria

- user sees selected frame with overlay
- user sees calculated angles
- user sees basic recommendations
- user sees uncertainty warnings when detection quality is poor

## 9. Phase 7: Rule Based Recommendation Engine

## Goal

Turn measurements into conservative fitting suggestions.

## Code tasks

- Create configurable fit ranges for road and triathlon aero.
- Add rule engine for saddle height, hip angle, reach, and elbow angle.
- Add severity levels.
- Add recommendation messages.
- Add confidence logic.
- Add fallback recommendations when data quality is low.

## Manual tasks

- Research and decide initial reference ranges.
- Write recommendation copy in a cautious style.
- Test recommendations against personal videos.
- Ask a knowledgeable cyclist or fitter to review wording if possible.

## Output

A rule based system that explains what may need adjustment.

## Done criteria

- recommendations are generated consistently
- wording does not overclaim
- each recommendation is tied to a measurement
- uncertain data results in a warning, not a confident suggestion

## 10. Phase 8: Before And After Comparison

## Goal

Make the app useful for iterative fitting.

## Code tasks

- Allow a fit session to have multiple attempts.
- Let user upload a second video after an adjustment.
- Compare measurements between attempts.
- Show measurement changes.
- Show whether the new values moved closer to the target range.
- Add simple visual comparison.

## Manual tasks

- Record a baseline video.
- Make a small real adjustment, for example saddle height by 3 to 5 mm.
- Record another video.
- Check whether the app reflects the change.

## Output

The user can see whether a small adjustment improved the measured position.

## Done criteria

- before and after attempts are stored
- measurement differences are displayed clearly
- user can understand what changed

## 11. Phase 9: Persistence And Basic Accounts

## Goal

Allow users to return to previous analyses.

## Code tasks

- Add PostgreSQL persistence if not already added.
- Add simple authentication if needed.
- Store sessions, videos, frames, measurements, and recommendations.
- Add analysis history page.
- Add delete session functionality.
- Add cleanup for deleted videos and frames.

## Manual tasks

- Decide whether auth is needed for private hobby use.
- If auth is added, choose provider:
  - Clerk
  - Supabase Auth
  - Auth.js
- Create account with chosen auth provider only if needed.
- Configure environment variables.

## Output

Users can save and revisit their fitting sessions.

## Done criteria

- previous sessions are visible
- user can open an old report
- user can delete old data

## 12. Phase 10: Deployment

## Goal

Deploy the MVP so it can be tested outside local development.

## Code tasks

- Add production Dockerfile for backend.
- Add deployment configuration.
- Configure CORS.
- Configure environment variables.
- Configure production storage.
- Add health endpoint.
- Add basic logging.
- Add error handling for failed jobs.

## Manual tasks

- Create Vercel account for frontend if not already available.
- Create backend hosting account:
  - Render
  - Fly.io
  - Railway
  - VPS provider
- Create PostgreSQL database:
  - Supabase
  - Neon
  - managed PostgreSQL on chosen platform
- Create object storage if needed:
  - Cloudflare R2
  - AWS S3
  - Supabase Storage
- Generate and save required environment variables:
  - database URL
  - storage credentials
  - backend API URL
  - allowed origins
- Configure domain only if needed.

## Output

A deployed MVP that can be tested from a normal browser.

## Done criteria

- frontend is deployed
- backend is deployed
- upload works in production
- analysis works in production
- reports can be opened from production URLs

## 13. Phase 11: Quality And Reliability

## Goal

Make the MVP less fragile.

## Code tasks

- Add upload validation.
- Add better error messages.
- Add confidence based warnings.
- Add cleanup jobs for temporary files.
- Add tests for angle calculation.
- Add tests for recommendation rules.
- Add logging around video processing.
- Add optional Sentry integration.

## Manual tasks

- Create a test set:
  - good side view
  - bad angle
  - poor lighting
  - loose clothing
  - rider too close
  - rider partly outside frame
- Test all samples and document failure modes.
- Decide which bad inputs should be rejected and which should show warnings.
- Create a short user guide.

## Output

A more reliable MVP with known limitations.

## Done criteria

- common bad inputs are handled gracefully
- errors are understandable
- known limitations are documented

## 14. Phase 12: Future Improvements

These should wait until the MVP works.

## Possible v2 features

- automatic pedal phase detection
- browser based local pose estimation
- front view analysis
- cleat and stance hints
- bike part detection
- saddle setback estimation
- aero pad position analysis
- PDF report export
- mobile friendly recording guide
- more advanced fit profiles
- discomfort tracking
- fitter review mode

## Manual tasks for v2

- collect more test videos
- gather feedback from real cyclists
- consult fitting resources or a fitter
- decide whether the project should remain private, open source, or public
- decide whether monetization is ever needed

## 15. External Accounts And API Keys Checklist

The core MVP does not need external AI API keys.

Needed only depending on deployment choices:

```txt
GitHub account
Vercel account
Backend hosting account
PostgreSQL provider account
Object storage account
Optional auth provider account
Optional Sentry account
Optional email provider account
```

Not needed for core analysis:

```txt
OpenAI API key
paid computer vision API
custom trained model hosting
GPU cloud account
```

GPU may be useful later, but the MVP should start with CPU based processing on selected frames.

## 16. Recommended Build Order

Recommended order:

```txt
1. Local MediaPipe prototype
2. Angle calculation
3. FastAPI upload and analysis endpoint
4. Next.js upload UI
5. Manual frame selection
6. Report page
7. Recommendations
8. Before and after comparison
9. Persistence
10. Deployment
```

Do not build authentication, payments, or public marketing pages before the analysis workflow works.
