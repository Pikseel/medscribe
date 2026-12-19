# Draws report/figures/pipeline.png (Figure 1). Run: python report/figures/make_pipeline.py
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
fig, ax = plt.subplots(figsize=(11, 2.6), dpi=200); ax.set_xlim(0, 11.3); ax.set_ylim(0, 2.6); ax.axis("off")
INK="#1f2a37"; TEAL="#0f766e"; SOFT="#e6f2f1"; MUT="#5b6472"
boxes=[("1  ASR + diarization","WhisperX, pyannote","asr/transcribe.py"),
       ("2  Speaker roles","TF-IDF + LR (trained by us)","roles/assign_roles.py"),
       ("3  SOAP note","Qwen2.5-7B, frozen prompt","notes/generate_note.py"),
       ("4  Demo","Gradio, text or audio","app/app.py")]
x0, w, gap, y, h = 1.05, 2.2, 0.38, 1.0, 1.15
xs=[x0+i*(w+gap) for i in range(4)]
for x,(t,s,f) in zip(xs,boxes):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=0.08",fc=SOFT,ec=TEAL,lw=1.4))
    ax.text(x+w/2,y+h-0.27,t,ha="center",va="center",fontsize=10.5,weight="bold",color=INK)
    ax.text(x+w/2,y+h/2-0.05,s,ha="center",va="center",fontsize=8.2,color=INK)
    ax.text(x+w/2,y+0.2,f,ha="center",va="center",fontsize=7.6,color=MUT,family="monospace")
def arrow(a,b,**k): ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=13,lw=1.4,color=TEAL,**k))
ax.text(0.45,y+h/2,"audio",ha="center",va="center",fontsize=10,weight="bold",color=INK)
arrow((0.72,y+h/2),(xs[0]-0.02,y+h/2))
for i in range(3): arrow((xs[i]+w+0.02,y+h/2),(xs[i+1]-0.02,y+h/2))
# text input into step 2
ax.text(0.45,0.3,"text\nA: … / B: …",ha="center",va="center",fontsize=9,weight="bold",color=INK)
ax.plot([0.95,xs[1]+w/2],[0.3,0.3],color=TEAL,lw=1.4)
arrow((xs[1]+w/2,0.3),(xs[1]+w/2,y-0.02))
lab=["segments: start, end,\nspeaker, text","+ role, role_prob","S / O / A / P"]
for i,l in enumerate(lab):
    ax.text(xs[i]+w+gap/2,y+h+0.33,l,ha="center",va="center",fontsize=7.4,color=MUT)
import os; plt.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pipeline.png"),bbox_inches="tight",facecolor="white")
