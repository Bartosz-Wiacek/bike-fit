import { FramesClient } from "./frames-client";

type FramesPageProps = {
  params: Promise<{
    fitId: string;
  }>;
};

export default async function FramesPage({ params }: FramesPageProps) {
  const { fitId } = await params;

  return <FramesClient fitId={fitId} />;
}
