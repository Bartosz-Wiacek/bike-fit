import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Terms and Disclaimer | Bike Fit Analyzer",
  description: "Terms of use and safety disclaimer for Bike Fit Analyzer"
};

const operatorName = process.env.NEXT_PUBLIC_PRIVACY_CONTROLLER_NAME || "Local operator";
const operatorContact = process.env.NEXT_PUBLIC_PRIVACY_CONTACT_EMAIL || "contact@example.com";
const operatorLocation = process.env.NEXT_PUBLIC_PRIVACY_CONTROLLER_LOCATION || "Local installation";

const effectiveDate = "July 7, 2026";

const sections = [
  {
    title: "Who operates the service",
    body: [
      `Bike Fit Analyzer is operated by ${operatorName}.`,
      `Operating location: ${operatorLocation}.`,
      `Contact email for questions, deletion requests, and legal notices: ${operatorContact}.`
    ]
  },
  {
    title: "Acceptance of these terms",
    body: [
      "By accessing the app, uploading a video, selecting frames, or viewing a report, you agree to these terms.",
      "Do not use the service if you do not agree with these terms or the Privacy Policy."
    ]
  },
  {
    title: "What the service provides",
    body: [
      "The service is a free tool that analyzes a side-view indoor trainer cycling video, lets you manually select key frames, estimates basic bike-fit angles, and generates cautious rule-based recommendations.",
      "The service does not provide accounts, paid plans, subscriptions, appointments, professional fitting services, medical services, or emergency support."
    ]
  },
  {
    title: "Not medical or professional advice",
    body: [
      "The service is informational only. It is not medical advice, diagnosis, treatment, injury assessment, injury prevention advice, physiotherapy, or a professional bike fit.",
      "If you have pain, an injury, numbness, medical concerns, or a history of health issues, stop using the service for that issue and consult a qualified medical professional, physiotherapist, or professional bike fitter.",
      "You are responsible for deciding whether any bike adjustment is safe for you, your bike, and your riding conditions."
    ]
  },
  {
    title: "Accuracy and limitations",
    body: [
      "Measurements are estimates generated from selected video frames, pose landmarks, deterministic geometry, and rule-based ranges.",
      "Results can be wrong if the camera angle, lighting, clothing, bike visibility, frame selection, body position, video quality, or pose detection confidence is poor.",
      "The report may suggest that a value is outside a starter target range, but it does not guarantee comfort, safety, performance, injury prevention, or an ideal bike position."
    ]
  },
  {
    title: "Eligibility",
    body: [
      "You must be at least 18 years old to use the service.",
      "The service is not intended for minors, and this app does not provide a parental or guardian consent flow.",
      "Minors must not use the service, and parents or guardians must not upload videos on behalf of minors.",
      "Do not upload videos of children, minors, bystanders, or any person who has not clearly agreed to the upload and processing."
    ]
  },
  {
    title: "Your upload responsibilities",
    body: [
      "Only upload videos that you own or have permission to use.",
      "Make sure the video does not include unnecessary sensitive information, medical details, identity documents, children, bystanders, private conversations, or content that infringes another person's rights.",
      "You are responsible for following the recording instructions and for keeping your fit session ID or report URL if you need deletion or support."
    ]
  },
  {
    title: "License to process uploads",
    body: [
      "You keep your rights to the videos and content you upload.",
      "You grant the operator a limited license to upload, store, process, analyze, extract frames from, create overlays from, generate reports from, display, debug, and delete your uploaded content as needed to provide and operate the service.",
      "This license ends when the related content is deleted, except where limited technical logs, backups, legal obligations, or security records must be retained for a short period."
    ]
  },
  {
    title: "Data retention and privacy",
    body: [
      "Uploaded raw videos are eligible for deletion after 24 hours by default, when the operator runs cleanup.",
      "Extracted frames, overlays, pose results, reports, and fit session metadata are eligible for deletion after 7 days by default, when the operator runs cleanup.",
      `The Privacy Policy explains what data is collected, why it is processed, who helps process it, and how to request deletion. Deletion requests can be sent to ${operatorContact}.`
    ]
  },
  {
    title: "Prohibited use",
    body: [
      "Do not upload illegal content, content you do not have the right to use, malware, files intended to disrupt the service, or content that violates another person's privacy or rights.",
      "Do not try to access other users' reports, bypass limits, probe private infrastructure, overload the service, scrape it aggressively, or interfere with normal operation."
    ]
  },
  {
    title: "Availability and changes",
    body: [
      "The service is provided as a free app and may be changed, limited, interrupted, or discontinued.",
      "Reports and uploaded media are temporary and may be deleted according to the retention windows above.",
      "The terms may be updated as the app changes."
    ]
  },
  {
    title: "No warranties",
    body: [
      "The service is provided as is and as available.",
      "The operator does not promise that the service will be uninterrupted, error-free, secure, compatible with every file, or accurate for every rider, bike, camera setup, or riding position.",
      "Nothing in these terms limits rights that cannot legally be limited."
    ]
  },
  {
    title: "Liability",
    body: [
      "To the maximum extent allowed by applicable law, the operator is not liable for bike adjustments, riding decisions, equipment changes, training decisions, injuries, losses, data loss, or indirect damages resulting from use of or reliance on the service.",
      "Nothing in these terms excludes or limits liability for death, personal injury, fraud, intentional misconduct, or any other liability that cannot be excluded or limited under applicable law."
    ]
  },
  {
    title: "Governing law",
    body: [
      "These terms are governed by the laws of Poland, unless mandatory consumer protection rules give you additional rights that cannot be waived.",
      `For questions about these terms, contact ${operatorContact}.`
    ]
  }
];

export default function TermsPage() {
  return (
    <article className="mx-auto max-w-3xl">
      <div className="rounded-3xl border border-ink/10 bg-paper/80 p-6 shadow-sm sm:p-8">
        <p className="text-sm font-semibold uppercase tracking-[0.18em] text-clay">
          Terms and disclaimer
        </p>
        <h1 className="mt-4 text-4xl font-bold tracking-tight">Terms and Disclaimer</h1>
        {(!process.env.NEXT_PUBLIC_PRIVACY_CONTACT_EMAIL || process.env.NEXT_PUBLIC_PRIVACY_CONTACT_EMAIL === "contact@example.com") && (
          <p className="mt-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-950">
            Local installation. The contact details below are examples. Manage stored data on the computer running the app.
          </p>
        )}
        <p className="mt-4 text-sm leading-6 text-ink/70">
          Effective date: {effectiveDate}. These terms explain how you may use Bike Fit Analyzer,
          what the service does not promise, and what responsibilities apply when you upload a
          cycling video. Contact email: {operatorContact}.
        </p>
      </div>

      <div className="mt-6 space-y-4">
        {sections.map((section) => (
          <section key={section.title} className="rounded-3xl border border-ink/10 bg-white/55 p-6">
            <h2 className="text-xl font-semibold">{section.title}</h2>
            <div className="mt-4 list-decimal space-y-3 pl-5 text-sm leading-6 text-ink/75 marker:font-bold marker:text-clay">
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
