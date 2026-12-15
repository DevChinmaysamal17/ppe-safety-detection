import { useState } from "react";
import LivePage from "./pages/LivePage.jsx";
import ComparePage from "./pages/ComparePage.jsx";
import ImagePage from "./pages/ImagePage.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";

const TABS = [
  ["live", "Live video", LivePage],
  ["compare", "Compare models", ComparePage],
  ["image", "Image", ImagePage],
  ["history", "History", HistoryPage],
];

export default function App() {
  const [tab, setTab] = useState("live");
  const Page = TABS.find((t) => t[0] === tab)[2];
  return (
    <div className="app">
      <header>
        <h1>PPE Monitor</h1>
        <nav>
          {TABS.map(([id, label]) => (
            <button key={id} className={id === tab ? "tab active" : "tab"} onClick={() => setTab(id)}>
              {label}
            </button>
          ))}
        </nav>
      </header>
      <main>
        <Page />
      </main>
    </div>
  );
}
