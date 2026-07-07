import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Privacy Policy | Bike Fit Analyzer",
  description: "Privacy information for Bike Fit Analyzer uploads and reports"
};

const controllerName = process.env.NEXT_PUBLIC_PRIVACY_CONTROLLER_NAME || "Bartosz Wiącek";
const controllerContact = process.env.NEXT_PUBLIC_PRIVACY_CONTACT_EMAIL || "bartek.wiacek1@gmail.com";
const controllerLocation = process.env.NEXT_PUBLIC_PRIVACY_CONTROLLER_LOCATION || "Polska, Warszawa";
const supervisoryAuthority =
  process.env.NEXT_PUBLIC_PRIVACY_SUPERVISORY_AUTHORITY ||
  "Prezes Urzędu Ochrony Danych Osobowych (UODO)";

const effectiveDate = "July 7, 2026";
const rawVideoRetention = "kept for up to 24 hours to debug failed reports, then deleted";
const reportRetention = "deleted after 7 days unless deletion is requested earlier";

const sections = [
  {
    title: "Who controls your data",
    body: [
      `The data controller is ${controllerName}.`,
      `Contact email: ${controllerContact}.`,
      `Operating location: ${controllerLocation}.`,
      "A data protection officer has not been appointed."
    ]
  },
  {
    title: "What this app does",
    body: [
      "Bike Fit Analyzer lets you upload a side-view indoor trainer cycling video, manually select key frames, and receive basic bike-fit measurements and cautious rule-based recommendations.",
      "The app is informational only. It is not a professional bike fit, medical advice, diagnosis, injury assessment, or treatment recommendation."
    ]
  },
  {
    title: "Data we collect",
    body: [
      "Uploaded video file, including any person, bike, room, sound, metadata, or other details visible or contained in the file.",
      "Video metadata such as filename, file type, file size, duration, frame rate, width, and height.",
      "Bike type, fit goal, and optional notes that you enter.",
      "Extracted frame images selected from the uploaded video.",
      "Pose landmarks, confidence values, calculated angles, warnings, overlays, recommendations, report data, timestamps, and fit session identifiers.",
      "Basic technical data handled by hosting providers, such as IP address, request logs, browser information, and security logs."
    ]
  },
  {
    title: "Sensitive data",
    body: [
      "Do not upload videos or notes that include unnecessary sensitive information.",
      "Do not include injury details, medical history, pain descriptions, health conditions, identity documents, children, bystanders, or other people who have not agreed to the upload.",
      "The app does not use uploaded videos or pose landmarks to identify you, recognize your face, verify identity, or train a custom model."
    ]
  },
  {
    title: "Why we use the data",
    body: [
      "To create and manage a fit session.",
      "To upload and temporarily process the cycling video.",
      "To extract candidate frames and let you select bottom, top, and stable riding frames.",
      "To run pose estimation, calculate angles, generate overlays, and produce a report.",
      "To show the report and allow before/after comparison when you choose to compare sessions.",
      "To protect the service, debug failures, prevent abuse, and keep deployment costs under control.",
      "To answer deletion, access, privacy, or support requests."
    ]
  },
  {
    title: "Legal bases",
    body: [
      "The main legal basis is that processing is necessary to provide the analysis you request.",
      "Where consent is required, the app will ask for a clear affirmative action before upload and you may withdraw consent by requesting deletion.",
      "Limited technical logging and security processing may rely on legitimate interests in operating, securing, and debugging the service.",
      "Legal obligations may apply if the operator is required to preserve or disclose limited information under applicable law."
    ]
  },
  {
    title: "Storage and retention",
    body: [
      `Raw uploaded videos are ${rawVideoRetention}.`,
      `Extracted frames, overlays, pose results, reports, and fit session metadata are ${reportRetention}.`,
      "Temporary processing files may be created while ffmpeg, OpenCV, or MediaPipe process a video. They are deleted after processing.",
      "Backups, provider logs, and security logs may exist for a limited time according to the relevant hosting provider settings.",
      `You can request deletion earlier by emailing ${controllerContact}. Include the fit session ID or report URL so the data can be located.`
    ]
  },
  {
    title: "Processors and service providers",
    body: [
      "The app may use hosting and infrastructure providers to run the frontend, backend, object storage, logs, and security services.",
      "The deployment uses Vercel for the frontend, Railway or Render for the backend, and Cloudflare R2 for uploaded videos, generated images, and report metadata.",
      "These providers process data only to operate the service and may store or access technical logs according to their own infrastructure and security practices.",
      "If providers or regions change, this policy should be updated before the change is used for public traffic."
    ]
  },
  {
    title: "International transfers",
    body: [
      "The service may use providers with infrastructure, support, or subprocessors outside your country or outside the European Economic Area.",
      "Where required, transfers should rely on appropriate safeguards such as adequacy decisions, standard contractual clauses, or provider data processing terms.",
      "Provider regions and data processing terms depend on the deployed Vercel, Railway or Render, and Cloudflare R2 configuration used for the public service."
    ]
  },
  {
    title: "Cookies and analytics",
    body: [
      "The MVP does not intentionally use marketing cookies, advertising cookies, or third-party analytics.",
      "Hosting providers may use strictly necessary technical cookies, security checks, or request logs to deliver and protect the service.",
      "If analytics, marketing pixels, or non-essential cookies are added later, this policy and any required consent flow must be updated first."
    ]
  },
  {
    title: "Automated processing",
    body: [
      "The report is generated automatically from selected frames using MediaPipe pose estimation, deterministic geometry, and rule-based recommendation logic.",
      "The app does not make medical decisions, legal decisions, credit decisions, employment decisions, or similarly significant decisions about you.",
      "Measurements may be wrong if the video angle, lighting, clothing, frame selection, or pose detection quality is poor."
    ]
  },
  {
    title: "Your rights",
    body: [
      "Depending on where you live, you may have rights to be informed, access your data, correct inaccurate data, delete data, restrict processing, object to processing, receive a portable copy, withdraw consent, or complain to a supervisory authority.",
      `For privacy requests, contact ${controllerContact}.`,
      `You may also contact ${supervisoryAuthority}.`,
      "To help locate your data, include your fit session ID, report URL, approximate upload date, and the email address you want used for the response. Do not send another copy of the video unless requested."
    ]
  },
  {
    title: "Security",
    body: [
      "The app should use HTTPS, private object storage, non-public media paths, short retention windows, upload limits, and limited operational logging.",
      "No internet service can guarantee perfect security. Upload only videos that you are comfortable processing through this service."
    ]
  },
  {
    title: "Children",
    body: [
      "The service is not intended for children or minors.",
      "This MVP does not provide a parental or guardian consent flow.",
      "Minors must not use the service, and parents or guardians must not upload videos on behalf of minors.",
      "Do not upload videos of children or videos that include children in the background."
    ]
  },
  {
    title: "Changes",
    body: [
      "This policy may be updated as the MVP changes. The effective date at the top of the page should be updated when material changes are made.",
      "Do not use this service if you do not agree with the current privacy policy."
    ]
  }
];

export default function PrivacyPage() {
  return (
    <article className="mx-auto max-w-3xl">
      <div className="rounded-3xl border border-ink/10 bg-paper/80 p-6 shadow-sm sm:p-8">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-clay">
          Privacy policy
        </p>
        <h1 className="mt-4 text-4xl font-bold tracking-tight">Privacy Policy</h1>
        <p className="mt-4 text-sm leading-6 text-ink/70">
          Effective date: {effectiveDate}. This policy describes how Bike Fit Analyzer handles
          uploaded videos, extracted frames, pose analysis data, reports, and technical data. For
          privacy requests, contact {controllerContact}.
        </p>
      </div>

      <div className="mt-6 space-y-4">
        {sections.map((section) => (
          <section key={section.title} className="rounded-3xl border border-ink/10 bg-white/55 p-6">
            <h2 className="text-xl font-semibold">{section.title}</h2>
            <div className="mt-4 space-y-3 text-sm leading-6 text-ink/75">
              {section.body.map((paragraph) => (
                <p key={paragraph}>{paragraph}</p>
              ))}
            </div>
          </section>
        ))}
      </div>
    </article>
  );
}
