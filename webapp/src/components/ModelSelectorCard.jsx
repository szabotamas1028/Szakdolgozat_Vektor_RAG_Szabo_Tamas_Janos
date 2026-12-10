import React, { useEffect, useState } from "react";
import { styles } from "../styles";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function ModelSelectorCard() {
  const [llmModels, setLlmModels] = useState([]);
  const [tokenizerModels, setTokenizerModels] = useState([]);

  const [selectedLlm, setSelectedLlm] = useState("");
  const [selectedTokenizer, setSelectedTokenizer] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    async function loadConfig() {
      try {
        setLoading(true);
        setError("");

        const res = await fetch(`${API_URL}/model-config`);
        const text = await res.text();

        if (!res.ok) {
          throw new Error(`HTTP ${res.status} - ${text}`);
        }

        const data = JSON.parse(text);

        setLlmModels(data.available.llm_models || []);
        setTokenizerModels(data.available.tokenizer_models || []);
        setSelectedLlm(data.current.llm_model || "");
        setSelectedTokenizer(data.current.tokenizer_model || "");
      } catch (err) {
        setError(`Nem sikerült betölteni a modelleket: ${err.message}`);
      } finally {
        setLoading(false);
      }
    }

    loadConfig();
  }, []);

  async function handleSave() {
    try {
      setSaving(true);
      setError("");
      setSuccess("");

      const res = await fetch(`${API_URL}/model-config`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          llm_model: selectedLlm,
          tokenizer_model: selectedTokenizer,
        }),
      });

      const text = await res.text();

      if (!res.ok) {
        throw new Error(`HTTP ${res.status} - ${text}`);
      }

      setSuccess("Modellek frissítve.");
    } catch (err) {
      setError(`Mentési hiba: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section style={styles.card}>
      <div style={styles.sectionHeader}>
        <h2 style={styles.sectionTitle}>Modellek</h2>
      </div>

      {loading ? (
        <div style={styles.hint}>Betöltés...</div>
      ) : (
        <>
          <div style={styles.selectorBlock}>
            <label style={styles.label}>LLM modell</label>
            <select
              value={selectedLlm}
              onChange={(e) => setSelectedLlm(e.target.value)}
              style={styles.select}
            >
              {llmModels.map((model) => (
                <option key={model} value={model}>
                  {model}
                </option>
              ))}
            </select>
          </div>

          <div style={styles.selectorBlock}>
            <label style={styles.label}>Tokenizáló modell</label>
            <select
              value={selectedTokenizer}
              onChange={(e) => setSelectedTokenizer(e.target.value)}
              style={styles.select}
            >
              {tokenizerModels.map((model) => (
                <option key={model} value={model}>
                  {model}
                </option>
              ))}
            </select>
          </div>

          <div style={styles.actions}>
            <div style={styles.hint}>
              Csak a backendben engedélyezett modellek választhatók.
            </div>

            <button
              onClick={handleSave}
              disabled={saving}
              style={{
                ...styles.button,
                ...(saving ? styles.buttonDisabled : {}),
              }}
            >
              {saving ? "Mentés..." : "Mentés"}
            </button>
          </div>

          {error && <div style={{ ...styles.errorText, marginTop: 12 }}>{error}</div>}
          {success && <div style={{ color: "#166534", marginTop: 12 }}>{success}</div>}
        </>
      )}
    </section>
  );
}