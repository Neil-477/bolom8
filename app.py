from pathlib import Path
from datetime import date
import io
import streamlit as st
from PIL import Image, ImageStat, ImageFilter
import plotly.express as px
import database as db
from history import render_history
from reports import make_csv, make_pdf

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
STATUSES = ["GREEN – MONITOR", "YELLOW – RECHECK", "RED – EXPERT REVIEW", "GREY – IMAGE QUALITY ISSUE"]

st.set_page_config(page_title="BloomGuard AI", page_icon="🌱", layout="wide", initial_sidebar_state="expanded")
db.init_db()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
:root{--forest:#174b35;--sage:#e7efe5;--cream:#f7f7f0;--ink:#1e3028}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;color:var(--ink)}
.stApp{background:#f7f8f4}
section[data-testid="stSidebar"]{background:#edf3eb;border-right:1px solid #dce6da}
h1,h2,h3{font-family:'Manrope',sans-serif;color:#174b35}
.hero{background:#174b35;color:white;padding:27px 30px;border-radius:18px;margin-bottom:22px}
.hero h1{color:white;margin:0;font-size:2.1rem}.hero p{color:#e0eee2;margin:6px 0 0}
.kpi{background:white;border:1px solid #e4eae1;border-radius:16px;padding:18px 20px;box-shadow:0 4px 16px #193d2710}
.kpi-label{color:#68786d;font-size:.88rem}.kpi-value{font-family:Manrope;font-size:2rem;font-weight:800;color:#174b35}
.notice{background:#fff8e7;border:1px solid #ead9a7;padding:12px 15px;border-radius:12px;color:#5d4a1c;font-size:.88rem}
.smallmuted{color:#6c7c70;font-size:.86rem}
div.stButton>button{border-radius:10px;font-weight:600}
div[data-testid="stMetric"]{background:white;border:1px solid #e4eae1;padding:12px;border-radius:14px}
</style>
""", unsafe_allow_html=True)

def disclaimer():
    st.markdown('<div class="notice">⚠️ <b>Prototype only.</b> This app does not diagnose plant disease. Demo statuses are manually selected and are not AI predictions.</div>', unsafe_allow_html=True)

def passport_options():
    rows = db.list_passports()
    return rows, {f"{r['cluster_id']} · {r['location']}": r["id"] for r in rows}

def image_quality(image):
    warnings=[]
    im=image.convert("RGB")
    if min(im.size)<300:
        warnings.append("Image is very small; try a larger photograph (at least 300 px on the shorter side).")
    brightness=sum(ImageStat.Stat(im.resize((100,100)).convert("L")).mean)/1
    if brightness<45:
        warnings.append("Image appears very dark. Retake in brighter natural light.")
    edges=im.resize((300,300)).filter(ImageFilter.FIND_EDGES)
    if ImageStat.Stat(edges.convert("L")).mean[0]<5:
        warnings.append("Image may be soft or blurry. Hold the phone steady and try again.")
    return warnings

def save_uploaded(upload, passport_id):
    image=Image.open(upload).convert("RGB")
    path=UPLOAD_DIR/f"passport_{passport_id}_{date.today().isoformat()}_{__import__('uuid').uuid4().hex[:8]}.jpg"
    image.save(path, "JPEG", quality=92)
    return path, image

def select_passport(label="Choose Bloom Passport"):
    rows, options=passport_options()
    if not rows:
        st.info("No passports yet. Create a Bloom Passport first.")
        return None
    choice=st.selectbox(label, list(options.keys()))
    return db.get_passport(options[choice])

with st.sidebar:
    st.markdown("## 🌱 BloomGuard AI")
    st.caption("Bloom Passport · Field observation")
    page=st.radio("NAVIGATION", ["Dashboard","Create Bloom Passport","Add Observation","Bloom History","Compare Observations","Reports","About BloomGuard"], label_visibility="collapsed")
    st.divider()
    st.markdown("**Language / ಭಾಷೆ**")
    language=st.selectbox("Interface labels",["English","ಕನ್ನಡ (essential labels)"],label_visibility="collapsed")
    st.caption("Local-first prototype · SQLite")
    if language.startswith("ಕನ್ನಡ"):
        st.caption("ಮುಖ್ಯ ಸೂಚನೆ: ಹೂವಿನ ಗುಚ್ಛವನ್ನು ಮರುಮರು ಛಾಯಾಚಿತ್ರಿಸಿ.")

if page=="Dashboard":
    st.markdown('<div class="hero"><h1>Welcome to BloomGuard AI</h1><p>Track every bloom. Understand every change.</p></div>',unsafe_allow_html=True)
    disclaimer()
    pcount,ocount,recent,activity,statuses=db.dashboard_stats()
    c1,c2,c3=st.columns(3)
    for col,label,value in [(c1,"Bloom Passports",pcount),(c2,"Total observations",ocount),(c3,"Clusters with observations",sum(1 for r in recent if r["observation_count"]>0))]:
        with col: st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>',unsafe_allow_html=True)
    st.write("")
    left,right=st.columns([1.25,1])
    with left:
        st.subheader("Recently updated clusters")
        if recent:
            for r in recent:
                with st.container(border=True):
                    a,b=st.columns([2,1])
                    a.markdown(f"**{r['cluster_id']} · {r['crop_name']}**")
                    a.caption(f"{r['location']} · Last observation: {r['last_seen'] or 'Not observed'}")
                    b.metric("Observations",r["observation_count"])
        else: st.info("Your registered clusters will appear here.")
    with right:
        st.subheader("Manual status distribution")
        if statuses:
            df=[{"Status":s["demo_status"],"Observations":s["n"]} for s in statuses]
            st.plotly_chart(px.pie(df,names="Status",values="Observations",hole=.58),use_container_width=True)
        else: st.info("Status chart appears after observations are saved.")
    st.subheader("Recent observation activity")
    if activity:
        for a in activity:
            st.markdown(f"• **{a['cluster_id']}** · {a['observation_date']} · {a['demo_status']}")
    else: st.caption("No observation activity yet.")
    with st.expander("Optional demonstration data"):
        st.write("Adds BG-001 with three generated illustration images. They are not real field evidence.")
        if st.button("Load demo data"):
            if db.add_demo_data(): st.success("Demo passport BG-001 added.")
            else: st.info("BG-001 already exists.")
            st.rerun()
        if st.button("Remove demo data"):
            db.remove_demo_data(); st.success("Demo passport and its observations removed."); st.rerun()

elif page=="Create Bloom Passport":
    st.title("Create Bloom Passport")
    st.write("Give one chilli-flower cluster a permanent identity. Use the same passport every time you photograph it.")
    with st.form("create_passport_form"):
        crop=st.text_input("Crop name",value="Green Chilli")
        location=st.text_input("Farm / field location",placeholder="e.g. Belagavi, Karnataka")
        regdate=st.date_input("Registration date",value=date.today())
        notes=st.text_area("Optional notes",placeholder="Field, row, plant marker or other identifying details")
        initial=st.file_uploader("Initial photograph (optional)",type=["jpg","jpeg","png"])
        submitted=st.form_submit_button("Create Bloom Passport",type="primary")
    if submitted:
        if not location.strip(): st.error("Please enter a location.")
        else:
            pid,cid=db.create_passport(crop.strip() or "Green Chilli",location.strip(),regdate,notes.strip())
            if initial:
                path,img=save_uploaded(initial,pid)
                db.add_observation(pid,date.today(),path,"Initial registration photograph","GREY – IMAGE QUALITY ISSUE" if image_quality(img) else "GREEN – MONITOR")
            st.success(f"Passport {cid} created successfully.")
            st.rerun()
    st.divider()
    st.subheader("Registered passports")
    query=st.text_input("Search by passport ID, crop or location")
    rows=db.list_passports(query)
    for r in rows:
        with st.container(border=True):
            a,b,c=st.columns([2,2,1])
            a.markdown(f"**{r['cluster_id']}** · {r['crop_name']}")
            b.caption(f"{r['location']} · Registered {r['registration_date']}")
            c.write(f"{r['observation_count']} observations")
            with st.expander(f"Manage {r['cluster_id']}"):
                newnotes=st.text_area("Passport notes",value=r["notes"] or "",key=f"notes_{r['id']}")
                if st.button("Save notes",key=f"save_{r['id']}"):
                    db.update_passport_notes(r["id"],newnotes); st.success("Notes updated.")
                confirm=st.checkbox(f"I understand this permanently deletes {r['cluster_id']} and its photos",key=f"confirm_{r['id']}")
                if st.button("Delete passport",key=f"delete_{r['id']}",disabled=not confirm):
                    db.delete_passport(r["id"]); st.success("Passport deleted."); st.rerun()

elif page=="Add Observation":
    st.title("Add Observation")
    st.write("Photograph the same flower cluster again and attach the image to its Bloom Passport.")
    st.markdown("**Capture guide**")
    st.markdown("1. Find your registered flower cluster.  2. Hold your phone steady.  3. Photograph the same cluster again.  4. Save the observation.  5. Compare with previous photographs.")
    passport=select_passport()
    if passport:
        st.info(f"Selected: {passport['cluster_id']} · {passport['location']}")
        capture_tab,upload_tab=st.tabs(["📷 Camera capture","⬆️ Upload photograph"])
        with capture_tab: camera=st.camera_input("Take a photograph of this cluster")
        with upload_tab: uploaded=st.file_uploader("Choose JPG, JPEG or PNG",type=["jpg","jpeg","png"],key="observation_upload")
        chosen=camera or uploaded
        obsdate=st.date_input("Observation date",value=date.today(),key="obsdate")
        notes=st.text_area("Observation notes",placeholder="What do you notice? Keep notes descriptive.")
        status=st.selectbox("Manually selected demo status",STATUSES)
        st.caption("MANUALLY SELECTED DEMO STATUS – NOT AN AI PREDICTION.")
        if chosen:
            try:
                preview=Image.open(chosen).convert("RGB")
                st.image(preview,caption="Photograph preview",width=360)
                warnings=image_quality(preview)
                for warning in warnings: st.warning(warning)
            except Exception: st.error("Could not read this image. Please try a JPG or PNG file.")
        if st.button("Save observation",type="primary",disabled=chosen is None):
            try:
                path,img=save_uploaded(chosen,passport["id"])
                db.add_observation(passport["id"],obsdate,path,notes,status)
                st.success("Observation saved to this Bloom Passport.")
                st.rerun()
            except Exception as e: st.error(f"Could not save image: {e}")

elif page=="Bloom History":
    st.title("Bloom History")
    passport=select_passport()
    if passport: render_history(passport)

elif page=="Compare Observations":
    st.title("Compare Observations")
    st.write("Compare two photographs belonging to the same Bloom Passport.")
    passport=select_passport()
    if passport:
        observations=db.list_observations(passport["id"])
        if len(observations)<2: st.info("Add at least two observations to enable comparison.")
        else:
            labels={f"#{o['id']} · {o['observation_date']}":o for o in observations}
            c1,c2=st.columns(2)
            with c1: first_label=st.selectbox("Earlier / reference photograph",list(labels.keys()),index=0)
            with c2: second_label=st.selectbox("Later photograph",list(labels.keys()),index=len(labels)-1)
            first,second=labels[first_label],labels[second_label]
            if first["id"]==second["id"]: st.warning("Choose two different observations.")
            else:
                l,r=st.columns(2)
                with l:
                    st.markdown(f"### {first['observation_date']}")
                    if Path(first["image_path"]).exists(): st.image(first["image_path"],use_container_width=True)
                    st.write(first["notes"] or "No notes")
                    st.caption(first["demo_status"])
                with r:
                    st.markdown(f"### {second['observation_date']}")
                    if Path(second["image_path"]).exists(): st.image(second["image_path"],use_container_width=True)
                    st.write(second["notes"] or "No notes")
                    st.caption(second["demo_status"])
                st.caption("Visual comparison only. BloomGuard AI does not automatically identify disease or diagnose plant health.")

elif page=="Reports":
    st.title("Reports")
    st.write("Export an observation record for one Bloom Passport.")
    passport=select_passport()
    if passport:
        obs=db.list_observations(passport["id"])
        st.metric("Observations included",len(obs))
        st.download_button("Download CSV report",make_csv(passport),file_name=f"{passport['cluster_id']}_report.csv",mime="text/csv")
        st.download_button("Download PDF report with photographs",make_pdf(passport),file_name=f"{passport['cluster_id']}_report.pdf",mime="application/pdf")

else:
    st.title("About BloomGuard AI")
    st.markdown("""
    **BloomGuard AI** is a local-first agricultural observation prototype created for the MakeForBelagavi / NSSC challenge.

    ### What is a Bloom Passport?
    A Bloom Passport gives one chilli-flower cluster a stable digital identity. Farmers can return to that same cluster, add dated photographs, write observations and compare visual changes over time.

    ### What this prototype can do
    - Register and manage flower-cluster passports.
    - Save camera captures and uploaded photographs locally.
    - Maintain a persistent observation timeline using SQLite.
    - Compare two photographs from the same cluster.
    - Record a user-selected demo status and export a report.

    ### What it cannot do
    - It does not detect disease or make AI predictions.
    - It does not recommend pesticides or treatments.
    - It does not provide weather data or replace agricultural experts.

    ### Manual status guide
    - **GREEN – MONITOR:** Continue routine observation.
    - **YELLOW – RECHECK:** Revisit the cluster and compare photographs again.
    - **RED – EXPERT REVIEW:** Seek confirmation from an agricultural expert.
    - **GREY – IMAGE QUALITY ISSUE:** Retake the photograph or request a review.
    """)
    disclaimer()

st.markdown("---")
st.caption("BloomGuard AI · College prototype · Local data is stored on this device. Back up the BloomGuard_AI folder to preserve records.")
