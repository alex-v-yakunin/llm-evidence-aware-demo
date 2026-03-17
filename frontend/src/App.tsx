import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./app/layout";
import AnswerTraceView from "./views/AnswerTraceView";
import CorpusView from "./views/CorpusView";
import EvidenceView from "./views/EvidenceView";
import ProvenanceLineageView from "./views/ProvenanceLineageView";
import RetrievalView from "./views/RetrievalView";
import SemanticInterpretationView from "./views/SemanticInterpretationView";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Navigate to="/semantic" replace />} />
          <Route path="semantic" element={<SemanticInterpretationView />} />
          <Route path="retrieval" element={<RetrievalView />} />
          <Route path="corpus" element={<CorpusView />} />
          <Route path="evidence" element={<EvidenceView />} />
          <Route path="provenance" element={<ProvenanceLineageView />} />
          <Route path="answer" element={<AnswerTraceView />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
