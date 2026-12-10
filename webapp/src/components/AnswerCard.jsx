import React from "react";
import { styles } from "../styles";

export default function AnswerCard({ answer, loading }) {
  return (
    <section style={styles.card}>
      <div style={styles.sectionHeader}>
        <h2 style={styles.sectionTitle}>Válasz</h2>
        {loading && <span style={styles.badge}>Feldolgozás</span>}
      </div>

      {loading ? (
        <div style={styles.loadingWrap}>
          <div style={styles.loadingDot} />
          <div style={styles.loadingDot} />
          <div style={styles.loadingDot} />
        </div>
      ) : (
        <div style={styles.answer}>{answer}</div>
      )}
    </section>
  );
}