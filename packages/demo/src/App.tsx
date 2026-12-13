import { useState } from 'react';
import { Compare } from './Compare';
import { Shop } from './Shop';
import { stopRecording, type Recording } from './recording';

export function App() {
  const [recording, setRecording] = useState<Recording | undefined>();

  if (recording) {
    return (
      <main>
        <h1>Raw vs protected session replay</h1>
        <p className="muted">
          Both replays come from the same visit. The protected one is what a replay vendor would receive with the
          privacy layer: clicks are unchanged, the cursor path between them is regenerated.
        </p>
        <Compare recording={recording} onRestart={() => location.reload()} />
      </main>
    );
  }
  return (
    <main>
      <Shop onFinish={() => setRecording(stopRecording())} />
    </main>
  );
}
