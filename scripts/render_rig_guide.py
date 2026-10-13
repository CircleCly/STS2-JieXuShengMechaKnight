from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / 'mvp' / 'assets' / 'concepts'
SOURCE = ROOT / 'jie_xusheng_anatomy_pose_v1.png'
OUTPUT = ROOT / 'jie_xusheng_rig_landmarks.png'
BASE = Image.open(SOURCE).convert('RGBA')
W, H, PANEL_X = 1580, 1536, 1040
FONT_PATH = Path(r'C:\Windows\Fonts\msyh.ttc')

def font(size):
    return ImageFont.truetype(str(FONT_PATH), size)

points = {
    '01': (438, 248), '02': (224, 342), '03': (140, 592), '04': (112, 736),
    '05': (632, 345), '06': (678, 568), '07': (628, 724), '08': (426, 680),
    '09': (365, 706), '10': (306, 1036), '11': (282, 1305),
    '12': (475, 709), '13': (535, 1034), '14': (625, 1308), '15': (431, 424),
}
bones = [
    ((438,248),(431,424)), ((431,424),(426,680)),
    ((224,342),(140,592)), ((140,592),(112,736)),
    ((632,345),(678,568)), ((678,568),(628,724)),
    ((365,706),(306,1036)), ((306,1036),(282,1305)),
    ((475,709),(535,1034)), ((535,1034),(625,1308)),
]
labels = [
    ('01','颈根 / 头部旋转'), ('02','画面左肩'), ('03','画面左肘'), ('04','画面左腕'),
    ('05','画面右肩'), ('06','画面右肘'), ('07','画面右腕'), ('08','骨盆中心 / Root'),
    ('09','画面左髋'), ('10','画面左膝'), ('11','画面左踝'),
    ('12','画面右髋'), ('13','画面右膝'), ('14','画面右踝'), ('15','胸腔中心 / Torso'),
]

im = Image.new('RGBA', (W,H), (16,23,34,255))
im.alpha_composite(BASE, (0,0))
d = ImageDraw.Draw(im, 'RGBA')
for a,b in bones:
    d.line((a,b), fill=(9,17,28,230), width=11)
    d.line((a,b), fill=(75,214,208,255), width=4)
for key,(x,y) in points.items():
    r=19
    d.ellipse((x-r,y-r,x+r,y+r), fill=(23,36,51,250), outline=(243,199,90,255), width=4)
    f=font(14); box=d.textbbox((0,0),key,font=f)
    d.text((x-(box[2]-box[0])/2, y-(box[3]-box[1])/2-2), key, font=f, fill=(255,244,208,255))

d.line((PANEL_X,0,PANEL_X,H), fill=(52,66,84,255), width=2)
d.text((1070,45),'骨骼与关节规划',font=font(30),fill=(231,237,245,255))
d.text((1070,91),'按认可概念稿估算的绑定基准',font=font(17),fill=(174,189,206,255))
d.line((1070,150,1535,150),fill=(52,66,84,255),width=2)
d.line((1080,190,1145,190),fill=(75,214,208,255),width=5)
d.text((1160,178),'骨骼轴',font=font(16),fill=(231,237,245,255))
d.ellipse((1320,180,1340,200),fill=(23,36,51,255),outline=(243,199,90,255),width=3)
d.text((1350,178),'关节枢轴',font=font(16),fill=(231,237,245,255))
d.text((1070,220),'关节点编号',font=font(21),fill=(243,199,90,255))
y=260
for n,label in labels:
    d.ellipse((1073,y+1,1099,y+27),fill=(23,36,51,255),outline=(243,199,90,255),width=3)
    f=font(10); box=d.textbbox((0,0),n,font=f)
    d.text((1086-(box[2]-box[0])/2,y+14-(box[3]-box[1])/2-1),n,font=f,fill=(255,244,208,255))
    d.text((1110,y),label,font=font(17),fill=(231,237,245,255))
    y += 35

d.line((1070,804,1535,804),fill=(52,66,84,255),width=2)
d.text((1070,824),'建议骨骼层级',font=font(21),fill=(243,199,90,255))
for yy,txt,x in [(866,'Root（骨盆）',1080),(897,'├ 躯干 → 颈根 → 头',1100),(928,'├ 左 / 右臂：肩 → 肘 → 腕 → 手',1100),(959,'└ 左 / 右腿：髋 → 膝 → 踝 → 足',1100)]:
    d.text((x,yy),txt,font=font(16),fill=(214,224,235,255))
d.line((1070,1022,1535,1022),fill=(52,66,84,255),width=2)
d.text((1070,1042),'拆件提示',font=font(21),fill=(243,199,90,255))
for yy,txt in [(1080,'头巾飘带、披风、腰绳作为'),(1108,'独立装饰链，避免牵动主骨骼。'),(1160,'肩甲、护肘、护膝跟随对应肢段；'),(1188,'接缝留在关节背面并预留遮挡。')]:
    d.text((1070,yy),txt,font=font(16),fill=(197,209,223,255))
d.rounded_rectangle((1070,1270,1535,1446),radius=12,fill=(26,39,55,255))
d.text((1090,1288),'估算说明',font=font(18),fill=(243,199,90,255))
for yy,txt in [(1325,'髋点被腰甲遮挡，位置按腿根轮廓估算。'),(1353,'标记用于第一轮摆位，后续需在 Godot'),(1381,'视口中对齐关节并检查旋转接缝。')]:
    d.text((1090,yy),txt,font=font(15),fill=(209,219,230,255))

im.convert('RGB').save(OUTPUT, optimize=True)
print(OUTPUT)
