from app.live_demo import greet

def test_greet():
    assert greet("Sir") == "Hello, Sir! DevSecOps pipeline is live now."
