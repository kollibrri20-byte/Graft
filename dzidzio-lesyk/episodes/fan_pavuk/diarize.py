import numpy as np, librosa, soundfile as sf, sys, json
from scipy.signal import butter, sosfilt
from sklearn.cluster import KMeans
x, sr = sf.read('full16k.wav')
t0, t1, k = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
y = x[int(t0*sr):int(t1*sr)]
hop = 160
b = sosfilt(butter(4, [250, 3500], 'band', fs=sr, output='sos'), y)
env = np.sqrt(np.convolve(b**2, np.ones(320)/320, 'same'))[::hop]
db = 20*np.log10(env+1e-6)
thr = np.percentile(db, 25) + 0.45*(np.percentile(db, 95)-np.percentile(db, 25))
act = db > thr
# fill gaps < 0.25s, remove blobs < 0.2s
n = len(act); segs = []; i = 0
while i < n:
    if act[i]:
        j = i; gap = 0
        while j < n and gap < 25:
            gap = 0 if act[j] else gap+1; j += 1
        segs.append([i, j-gap]); i = j
    else: i += 1
segs = [s for s in segs if s[1]-s[0] > 20]
f0, vf, vp = librosa.pyin(y, fmin=70, fmax=400, sr=sr, frame_length=1024, hop_length=hop)
mf = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20, hop_length=hop)
F = []
for a, c in segs:
    p = f0[a:c]; p = p[~np.isnan(p)]
    F.append(np.r_[np.log(np.median(p)) * 3 if len(p) > 5 else np.log(140)*3, mf[1:14, a:c].mean(1)/15])
F = np.array(F)
lab = KMeans(k, n_init=20, random_state=0).fit_predict(F)
out = []
for (a, c), l, f in zip(segs, lab, F):
    out.append(dict(t0=round(a*hop/sr, 2), t1=round(c*hop/sr, 2), spk=int(l), f0=round(float(np.exp(f[0]/3)))))
    print(f"{t0+a*hop/sr:7.2f}-{t0+c*hop/sr:7.2f} spk{l} f0={np.exp(f[0]/3):4.0f}")
json.dump(dict(start=t0, end=t1, segs=out, env=db.tolist(), thr=float(thr)), open('diar.json', 'w'))
