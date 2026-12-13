from pathlib import Path
import streamlit as st
from database import list_observations

def render_history(passport):
    observations = list_observations(passport["id"])
    st.subheader(f"Bloom history · {passport['cluster_id']}")
    st.caption(f"{passport['crop_name']} · {passport['location']} · Registered {passport['registration_date']}")
    st.metric("Total observations", len(observations))
    if not observations:
        st.info("No observations yet. Add the first photograph to begin this cluster's visual history.")
        return
    for item in reversed(observations):
        with st.container(border=True):
            left, right = st.columns([1, 1.5])
            with left:
                path = Path(item["image_path"])
                if path.exists():
                    st.image(str(path), use_container_width=True)
                else:
                    st.warning("Image file is missing.")
            with right:
                st.markdown(f"**{item['observation_date']}**")
                st.write(item["notes"] or "No notes added.")
                st.markdown(f"**Status:** {item['demo_status']}")
                st.caption("MANUALLY SELECTED DEMO STATUS – NOT AN AI PREDICTION.")
