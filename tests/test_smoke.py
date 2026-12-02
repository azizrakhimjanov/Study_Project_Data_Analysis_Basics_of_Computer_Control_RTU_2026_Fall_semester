"""Smoke tests for model training, evaluation, prediction, PLC logic, and OPC UA communication."""
import asyncio, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from tools.make_dummy_dataset import make


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    d = tmp_path_factory.mktemp("data"); make(d, n=60); return d


def test_train_evaluate_predict(dataset, tmp_path):
    from ai.train import train
    from ai.evaluate import evaluate
    from ai.predict import Classifier
    hist = train(data_dir=dataset, out_dir=tmp_path, epochs=3, img_size=64, verbose=False)
    assert len(hist["train_loss"]) == 3 and (tmp_path / "best.pt").exists()
    m = evaluate(data_dir=dataset, out_dir=tmp_path)
    assert 0.0 <= m["accuracy"] <= 1.0 and (tmp_path / "figures" / "roc_curve.png").exists() and "TP" in m
    clf = Classifier(tmp_path / "best.pt")
    label, conf = clf.predict(next((dataset / "defect").glob("*.png")))
    assert label in clf.class_names and 0 < conf <= 1


def test_resume(dataset, tmp_path):
    from ai.train import train
    train(data_dir=dataset, out_dir=tmp_path, epochs=1, img_size=64, verbose=False)
    h = train(data_dir=dataset, out_dir=tmp_path, epochs=2, img_size=64, resume=True, verbose=False)
    assert len(h["train_loss"]) == 2


def test_plc_logic(dataset):
    from plc.plc_sim import PlcSimulator, find_images, random_inspector
    sim = PlcSimulator(random_inspector, find_images(dataset), speed=0.5, spawn_every=0.5)
    for _ in range(20): sim.tick(0.1)
    assert sim.snapshot()[0]["Conveyor_Run"] is False          # nothing runs before Start
    sim.set_tag("Start_Btn", True); sim.tick(0.1); sim.set_tag("Start_Btn", False)
    for _ in range(100): sim.tick(0.1)
    assert sim.snapshot()[0]["Conveyor_Run"] is True           # seal-in kept it running
    assert sim.snapshot()[0]["Cnt_Total"] > 0
    sim.set_tag("E_Stop", True); sim.tick(0.1)
    assert sim.snapshot()[0]["Conveyor_Run"] is False          # E-stop wins


def test_opc_roundtrip():
    from opc_comm.server import build_server
    from opc_comm.client import OpcBridge
    ep = "opc.tcp://127.0.0.1:48400/plc/"
    async def run():
        s = await build_server(ep)
        async with s:
            b = OpcBridge(ep)
            await b.write({"Last_Label": "defect", "Last_Conf": 0.9, "Cnt_Total": 5})
            return await b.read(["Last_Label", "Last_Conf", "Cnt_Total"])
    r = asyncio.run(run())
    assert r["Last_Label"] == "defect" and r["Cnt_Total"] == 5
