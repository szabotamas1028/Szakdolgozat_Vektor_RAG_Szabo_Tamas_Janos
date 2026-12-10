import React, { useState } from "react";
import { styles } from "../styles";

export default function TestButton({ apiUrl }) {
  const [isRunning, setIsRunning] = useState(false);
  const [message, setMessage] = useState("");
  const [hasError, setHasError] = useState(false);

  async function runTest() {
    setIsRunning(true);
    setMessage("");
    setHasError(false);

    try {
      const response = await fetch(`${apiUrl}/rag-test?limit=2`, {
        method: "POST",
      });

      if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
      }

      const data = await response.json();

      console.log("RAG test result:", data);

      setMessage(
        `Teszt lefutott. Tesztek száma: ${data.test_count}. A részletes RAG Triad logot a backend konzolban látod.`
      );
    } catch (error) {
      console.error("RAG test failed:", error);
      setHasError(true);
      setMessage("Hiba történt a RAG teszt futtatása közben.");
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <section style={styles.card}>
      <div style={styles.sectionHeader}>
        <div>
          <h2 style={styles.sectionTitle}>RAG tesztelés</h2>
          <p style={styles.testDescription}>
            Lefuttatja a tesztkérdéseket, majd a backend konzolra kiírja a választ,
            a reranking előtti chunkokat és a reranking utáni chunkokat.
          </p>
        </div>
      </div>

      <div style={styles.actions}>

        <button
          onClick={runTest}
          disabled={isRunning}
          style={{
            ...styles.button,
            ...(isRunning ? styles.buttonDisabled : {}),
          }}
        >
          {isRunning ? "Tesztelés folyamatban..." : "Tesztelés indítása"}
        </button>
      </div>

      {message && (
        <div
          style={
            hasError
              ? styles.testStatusError
              : styles.testStatusSuccess
          }
        >
          <strong>{hasError ? "Hiba" : "Sikeres futtatás"}</strong>
          <p style={styles.testStatusText}>{message}</p>
        </div>
      )}
    </section>
  );
}