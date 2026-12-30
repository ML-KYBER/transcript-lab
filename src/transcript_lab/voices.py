import math

import numpy as np

from .models import VERSIONS
from .passes import SR

DIARISER = "mlx-community/Nemotron-3-Diarization"
EARS = "aufklarer/SpeechBrain-ECAPA-VoxCeleb-20M-MLX"
HOP = 160
PIECE = 240
ALIKE = 0.5


def hear_pieces(audio):
    from mlx_audio.vad import load
    model = load(DIARISER, revision=VERSIONS[DIARISER])
    model.set_streaming_config("offline")
    edges = np.linspace(0, len(audio) // HOP, math.ceil(len(audio) / SR / PIECE) + 1).astype(int)
    for a, b in zip(edges, edges[1:], strict=False):
        yield int(a), np.array(model.generate(audio[a * HOP:b * HOP]).speaker_probs)[:b - a]


def voice_prints(audio, pieces):
    from mlx_audio.codec import EcapaSpeakerEmbeddingExtractor
    ears, found = EcapaSpeakerEmbeddingExtractor.from_pretrained(EARS, revision=VERSIONS[EARS]), []
    for k, (at, probs) in enumerate(pieces):
        on = probs > 0.5
        alone = on.sum(1) == 1
        for v in range(probs.shape[1]):
            frames = np.flatnonzero(on[:, v] & alone)
            if len(frames) < 50:
                frames = np.flatnonzero(on[:, v])
            if len(frames) < 30:
                continue
            x = np.concatenate([audio[(at + f) * HOP:(at + f + 1) * HOP] for f in frames[:6000]])
            cuts = [x[i:i + 6 * SR] for i in range(0, len(x), 6 * SR)]
            prints = [np.array(ears.encode(c)) for c in cuts if len(c) >= min(len(x), 2 * SR)]
            found.append({"piece": k, "voice": v, "seconds": len(frames) / 100, "print": np.mean(prints, 0)})
    return found


def same_people(found):
    groups = [{"members": [(f["piece"], f["voice"])], "print": f["print"] / np.linalg.norm(f["print"]) * min(f["seconds"], 60)}
              for f in found]
    while len(groups) > 1:
        E = np.array([g["print"] / np.linalg.norm(g["print"]) for g in groups])
        S = E @ E.T
        for i, g in enumerate(groups):
            for j, h in enumerate(groups):
                if i <= j or {p for p, _ in g["members"]} & {p for p, _ in h["members"]}:
                    S[i, j] = -1
        i, j = np.unravel_index(S.argmax(), S.shape)
        if S[i, j] <= ALIKE:
            break
        groups[j] = {"members": groups[j]["members"] + groups[i]["members"], "print": groups[j]["print"] + groups[i]["print"]}
        del groups[i]
    return [g["members"] for g in groups]


def frame_scores(audio):
    pieces = list(hear_pieces(audio))
    people = same_people(voice_prints(audio, pieces))
    P = np.zeros((max(1, len(people)), sum(len(probs) for _, probs in pieces)), np.float32)
    for k, members in enumerate(people):
        for piece, voice in members:
            at, probs = pieces[piece]
            P[k, at:at + len(probs)] = probs[:, voice]
    P = np.clip(P, 1e-4, 1 - 1e-4)
    return np.log(P / (1 - P)), P.max(0) > 0.5
