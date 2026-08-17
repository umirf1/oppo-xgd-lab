"""Product method, capability and limitation page."""

from __future__ import annotations

import streamlit as st


def render_method() -> None:
    """Explain what the finished application does and does not claim."""
    st.markdown("## Method and scope")
    st.caption("Release 1.0 · team analysis, player analysis, comparison and reporting")
    st.markdown(
        """
        <div class="method-grid">
          <div class="method-card"><span>Target</span><h3>Non-penalty xG difference</h3><p>Opta uses exact non-penalty fields when supplied. Aggregate Wyscout data estimates npxG by subtracting penalty attempts at the configured value.</p></div>
          <div class="method-card"><span>Relationship</span><h3>Pearson and Spearman</h3><p>Each varying numeric metric is compared with npxGD. Results retain sample size, missingness, p-value, adjusted q-value and confidence.</p></div>
          <div class="method-card"><span>Taxonomy</span><h3>Frequency is not quality</h3><p>Volume, successful volume, success rate, share, average and output remain separate so action frequency is never described as efficiency.</p></div>
          <div class="method-card"><span>Players</span><h3>One player, one match</h3><p>Player relationships are calculated separately across that player's qualifying appearances. Zero-minute rows are auditable but excluded.</p></div>
          <div class="method-card"><span>Stability</span><h3>Stress-test the signal</h3><p>Bootstrap intervals and leave-one-out ranges show whether a relationship is directionally consistent or driven by a small number of matches.</p></div>
          <div class="method-card"><span>Boundary</span><h3>Hypothesis, not causality</h3><p>The app identifies patterns worth reviewing on video. It does not isolate opponent strength, score effects or player causal impact without suitable event/context data.</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("### Supported now")
    st.markdown(
        """
        - Wyscout paired-row team match exports with grouped metric expansion.
        - Opta team match exports with exact npxG fields.
        - Opta player match exports joined to matching Opta team npxGD.
        - Team and player comparison, deterministic reports and portable exports.
        """
    )
    st.markdown("### Deliberately unavailable")
    st.markdown(
        """
        - Game-state and minute-window filters without timestamped event data.
        - Silent equivalence claims between provider definitions.
        - Automated position inference when the provider export omits position.
        - AI-written conclusions or causal player-impact scores.
        """
    )
    st.warning("Correlation is not causation. Use this to identify patterns for video review.")
