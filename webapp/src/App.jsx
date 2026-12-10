import React, { useEffect, useState } from "react";
import Header from "./components/Header";
import QuestionForm from "./components/QuestionForm";
import AnswerCard from "./components/AnswerCard";
import ErrorCard from "./components/ErrorCard";
import DocumentsCard from "./components/DocumentsCard";
import TokenizerCard from "./components/TokenizerCard";
import ModelSelectorCard from "./components/ModelSelectorCard";
import TestButton from "./components/TestButton";
import { styles } from "./styles";


const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [documents, setDocuments] = useState([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [documentsError, setDocumentsError] = useState("");

  useEffect(() => {
    async function loadDocuments() {
      try {
        setDocumentsLoading(true);
        setDocumentsError("");

        const res = await fetch(`${API_URL}/documents`);
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }

        const data = await res.json();
        setDocuments(data || []);
      } catch (err) {
        setDocumentsError(`Nem sikerült betölteni a dokumentumokat: ${err.message}`);
      } finally {
        setDocumentsLoading(false);
      }
    }

    loadDocuments();
  }, []);

  async function handleAsk() {
    if (!question.trim()) return;

    setLoading(true);
    setError("");
    setAnswer("");

    try {
      const res = await fetch(`${API_URL}/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question }),
      });

      const text = await res.text();

      if (!res.ok) {
        throw new Error(`HTTP ${res.status} - ${text}`);
      }

      const data = JSON.parse(text);
      setAnswer(data.answer || "");
    } catch (err) {
      setError(`Hiba történt: ${err.message}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={styles.page}>
      <div style={styles.shell}>
        <Header />

        <DocumentsCard
          documents={documents}
          loading={documentsLoading}
          error={documentsError}
        />

        <ModelSelectorCard />

        <TokenizerCard />

        <QuestionForm
          question={question}
          setQuestion={setQuestion}
          onAsk={handleAsk}
          loading={loading}
        />

        {error && <ErrorCard error={error} />}

        {(loading || answer) && (
          <AnswerCard answer={answer} loading={loading} />
        )}

         <TestButton apiUrl={API_URL} />
      </div>
    </div>
  );
}