from pydantic import BaseModel

class PosInfo(BaseModel):
    x: float
    y: float
    z: float
    pitch: float
    yaw: float


class PlayerTickInfo(BaseModel):
    name: str
    steamid: int
    pos_info: PosInfo
    is_alive: bool
    info_is_this_perspective: bool
    weapon: str = "N/A"

    