import React from "react";
import { styles } from "../styles";

export default function ErrorCard({ error }) {
  return (
    <section style={{ ...styles.card, ...styles.errorCard }}>
      <div style={styles.errorTitle}>Hiba</div>
      <div style={styles.errorText}>{error}</div>
    </section>
  );
}