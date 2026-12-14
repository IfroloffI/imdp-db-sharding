"""Построение рисунков записки в Windows. Требуется Pillow."""
from PIL import Image, ImageDraw, ImageFont
import csv
from model import OUT

with (OUT / 'summary.csv').open() as f:
    data = {(int(r['hot']),int(r['rate']),r['mode']):r for r in csv.DictReader(f)}
ink,blue,red,gray = '#172c40','#006875','#ad4923','#526594'
def new(h):
    global im,d
    im = Image.new('RGB',(1500,h),'white')
    d = ImageDraw.Draw(im)
def label(x,y,s,c=ink,size=36,anchor='mm'):
    d.text((x,y),s,font=ImageFont.truetype('times.ttf',size),fill=c,anchor=anchor)
def line(points,c=ink,w=4):
    d.line(points,fill=c,width=w)
def box(x,y,w,s):
    d.rectangle((x-w//2,y-46,x+w//2,y+46),outline=ink,width=4)
    label(x,y,s)
def arrow(x,y,X,Y):
    line([(x,y),(X,Y)])
    d.polygon([(X,Y),(X-20,Y-10),(X-20,Y+10)] if X>x else [(X,Y),(X-10,Y-20),(X+10,Y-20)],fill=ink)
def save(i):
    im.save(OUT/f'fig{i}.png')

new(550)
box(125,270,230,'Источник')
arrow(240,270,300,270)
box(470,270,340,'Маршрутизатор')
line([(640,270),(700,270)])
line([(700,65),(700,470)])
line([(1220,65),(1220,470)])
for j in range(4):
    y=65+135*j
    arrow(700,y,760,y)
    box(960,y,400,f'FIFO → обработчик {j}')
    line([(1160,y),(1220,y)])
arrow(1220,270,1280,270)
box(1385,270,210,'Ответ')
save(1)

new(1180)
for y,s in [(65,'Начало прогона'),(1105,'Конец')]:
    d.rounded_rectangle((520,y-45,980,y+45),45,outline=ink,width=4)
    label(750,y,s)
arrow(750,110,750,158)
d.polygon([(750,158),(1110,260),(750,362),(390,260)],outline=ink,width=4)
label(750,260,'Есть ещё запрос?')
label(800,390,'Да')
arrow(750,362,750,430)
box(750,476,900,'Выбрать шард и время освобождения')
arrow(750,522,750,580)
box(750,626,900,'Найти начало и конец, обновить календарь')
arrow(750,672,750,730)
box(750,776,900,'Учесть ожидание, занятость и время ответа')
line([(300,776),(100,776),(100,260)])
arrow(100,260,390,260)
label(1190,224,'Нет')
line([(1110,260),(1380,260),(1380,939)])
line([(1380,939),(1200,939)])
d.polygon([(1200,939),(1220,929),(1220,949)],fill=ink)
box(750,939,900,'Рассчитать показатели и проверить баланс')
arrow(750,985,750,1060)
save(2)

for i,metric,levels,rates,series,title in [
 (3,'throughput',range(0,251,50),[30,45,80,120,180,220],
 [('single','1 узел',red),('two','2 узла',gray),('hash','4 узла',blue)],'Завершено, запросов/с'),
 (4,'p95_ms',range(0,701,100),[30,45,80,120,180],
 [('hash','4 шарда',red),('pool','Общая очередь',blue)],'p95, мс')]:
    new(730)
    label(30,40,title,anchor='lm')
    for j,(_,name,c) in enumerate(series):
        x=620+j*285
        line([(x,40),(x+50,40)],c,8)
        label(x+65,40,name,c,34,'lm')
    X=lambda r:135+1260*r/max(rates)
    Y=lambda v:590-470*v/max(levels)
    for v in levels:
        label(105,Y(v),str(v),anchor='rm')
        line([(135,Y(v)),(1410,Y(v))],'#cbd4db',2)
    for r in rates:
        label(X(r),630,str(r))
    label(770,691,'Входная интенсивность, запросов/с')
    for m,_,c in series:
        pts=[(X(r),Y(float(data[0,r,m][metric]))) for r in rates]
        line(pts,c,7)
        for x,y in pts:
            d.ellipse((x-10,y-10,x+10,y+10),fill=c)
    save(i)
new(600)
for j in range(4):
    x=235+335*j
    label(x,550,f'Шард {j}')
    for k,(mode,name,c) in enumerate([('range','Диапазоны',red),('hash','Хеш',blue)]):
        v=float(data[1,120,mode]['u'+str(j)])
        a=x-120+k*130
        d.rectangle((a,500-340*v,a+110,500),fill=c)
        label(a+55,465-340*v,f'{100*v:.1f}%'.replace('.',','),size=33)
        label(565+340*k,45,name,c,42)
save(5)
