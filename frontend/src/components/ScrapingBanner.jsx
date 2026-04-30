import { useState, useEffect } from "react";
import "./ScrapingBanner.css";

// Approximate timing per source so the message feels realistic
const STEPS = [
  { msg: "Fetching from RemoteOK…",              duration: 4000  },
  { msg: "Scanning Remotive…",                   duration: 4000  },
  { msg: "Reading We Work Remotely feed…",       duration: 4000  },
  { msg: "Searching LinkedIn — this takes a moment…", duration: 25000 },
  { msg: "Searching Indeed worldwide…",          duration: 20000 },
  { msg: "Saving results to database…",          duration: Infinity },
];

export default function ScrapingBanner({ active }) {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    if (!active) {
      setStepIndex(0);
      return;
    }

    let current = 0;
    function advance() {
      current++;
      if (current < STEPS.length - 1) {
        setStepIndex(current);
        timer = setTimeout(advance, STEPS[current].duration);
      } else {
        setStepIndex(STEPS.length - 1);
      }
    }
    let timer = setTimeout(advance, STEPS[0].duration);
    return () => clearTimeout(timer);
  }, [active]);

  if (!active) return null;

  return (
    <div className="scraping-banner" role="status" aria-live="polite">
      <div className="scraping-track">
        <div className="scraping-bar" />
      </div>
      <div className="scraping-body">
        <span className="scraping-dots">
          <span /><span /><span />
        </span>
        <span className="scraping-msg">{STEPS[stepIndex].msg}</span>
        <span className="scraping-note">LinkedIn &amp; Indeed may take up to 60 s</span>
      </div>
    </div>
  );
}
