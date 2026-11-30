"""FishCBIR final: one fixed 951-dimensional retrieval configuration."""
from __future__ import annotations
import argparse, csv, hashlib, json, sqlite3, time, zipfile
from contextlib import closing
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageTk, ImageDraw
from fishcbir.features import FeatureParameters, extract
from fishcbir.preprocessing import preprocess
from fishcbir.database import load_feature_matrix, config_key
from fishcbir.distance import distances, calibration
from fishcbir.spatial_glcm import spatial_vectors
ROOT=Path(__file__).resolve().parent
GROUPS={'color':('hsv','moments','spatial'),'shape':('geometry','contour','fourier'),'texture':('glcm','lbp')}
DIM={**FeatureParameters().dimensions(),'glcm':320}
OUT=ROOT/'outputs'

def decode(raw):
    bgr=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    if bgr is None: raise ValueError('Không đọc được ảnh.')
    return cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)

def resize(rgb):
    h,w=rgb.shape[:2]; s=min(640/w,320/h); nw,nh=max(1,round(w*s)),max(1,round(h*s)); canvas=np.full((320,640,3),255,np.uint8)
    x,y=(640-nw)//2,(320-nh)//2; canvas[y:y+nh,x:x+nw]=cv2.resize(rgb,(nw,nh),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR); return canvas

class Search:
    def __init__(self):
        t=time.perf_counter(); self.archive=ROOT/'images.zip'; db=ROOT/'data/fish.db'; model=json.loads((ROOT/'model.json').read_text(encoding='utf8'))
        for f,k in [(self.archive,'archive_sha256'),(db,'database_sha256')]:
            with f.open('rb') as fp:
                if hashlib.file_digest(fp,'sha256').hexdigest()!=model[k]: raise ValueError(f'Dữ liệu không khớp bản phát hành: {f.name}')
        self.X={}; self.members={}; self.sha_ids={}
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as con:
            rows=con.execute('SELECT image_id,zip_member,sha256 FROM images ORDER BY image_id').fetchall()
            self.ids=[r[0] for r in rows]; self.idx={i:j for j,i in enumerate(self.ids)}
            self.members={r[0]:r[1] for r in rows}; self.sha_ids={r[2]:r[0] for r in rows}
            for family,dim in DIM.items():
                key=model['glcm_config_key'] if family=='glcm' else config_key(family,FeatureParameters().config_for(family))
                ids,X=load_feature_matrix(con,key)
                if ids!=self.ids or X.shape!=(1000,dim) or not np.isfinite(X).all():raise ValueError('Vector không hợp lệ: '+family)
                self.X[family]=X.astype(float)
        self.sd,self.scale=calibration(self.X); self.load_ms=(time.perf_counter()-t)*1000
    def image(self,iid):
        with zipfile.ZipFile(self.archive) as z: return decode(z.read(self.members[iid]))
    def query(self,iid=None,path=None,threshold=245):
        t=time.perf_counter(); fallback=None
        if path is not None:
            raw=Path(path).read_bytes(); rgb=resize(decode(raw)); prep=preprocess(rgb,whiteness_threshold=threshold); q=extract(prep,FeatureParameters()); vectors,missing=spatial_vectors(prep);q['glcm']=vectors['4x2'];fallback=missing['4x2']; excluded=self.sha_ids.get(hashlib.sha256(raw).hexdigest()); label='external:'+Path(path).name
        else:
            iid=str(iid).strip().zfill(4)
            if iid not in self.idx:raise ValueError('ID phải từ 0000 đến 0999.')
            rgb=self.image(iid);prep=preprocess(rgb);q={k:X[self.idx[iid]] for k,X in self.X.items()}; excluded=iid;label='gallery:'+iid
        part={k:distances(q[k],X,k,self.sd[k])/self.scale[k] for k,X in self.X.items()}
        contrib={g:sum(part[k] for k in ks)/8 for g,ks in GROUPS.items()}; total=sum(contrib.values());
        if excluded is not None:total[self.idx[excluded]]=np.inf
        rank=np.argsort(total,kind='stable')[:5]
        result=[dict(rank=r,image_id=self.ids[j],distance_total=float(total[j]),**{g:float(v[j]) for g,v in contrib.items()}) for r,j in enumerate(rank,1)]
        meta=dict(query=label,dimensions=951,spatial_glcm='4x2',weight_per_descriptor=0.125,mask_ratio=prep.mask_ratio,mask_status=prep.status,threshold=threshold if path is not None else 250,excluded_id=excluded,query_ms=(time.perf_counter()-t)*1000,load_ms=self.load_ms,glcm_fallback_blocks=fallback)
        return rgb,prep.mask,result,meta

def export(search,rgb,mask,rows,meta):
    OUT.mkdir(exist_ok=True); prefix=OUT/(time.strftime('%Y%m%d_%H%M%S')+'_'+str(time.time_ns()%10**9))
    with prefix.with_suffix('.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    prefix.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    canvas=Image.new('RGB',(1200,365),'white'); d=ImageDraw.Draw(canvas)
    def tile(a,x,y): canvas.paste(Image.fromarray(a).resize((230,115),Image.Resampling.LANCZOS),(x,y))
    d.text((12,10),'FishCBIR FINAL | 951 dimensions | Top 5',fill='black');tile(rgb,350,30);tile(np.repeat((mask.astype(np.uint8)*255)[...,None],3,axis=2),600,30); d.text((350,150),'QUERY',fill='black');d.text((600,150),'MASK',fill='black')
    for i,r in enumerate(rows):
        x=5+240*i;tile(search.image(r['image_id']),x,190);d.text((x,310),f"#{r['rank']}  ID {r['image_id']}  D={r['distance_total']:.4f}",fill='black')
        d.text((x,329),f"Color {r['color']:.3f} | Shape {r['shape']:.3f}",fill='black');d.text((x,345),f"Texture {r['texture']:.3f}",fill='black')
    canvas.save(prefix.with_suffix('.png'));return prefix

def gui(search):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    root=tk.Tk();root.title('FishCBIR FINAL — Tìm kiếm ảnh cá');root.geometry('1120x620');root.minsize(990,560)
    iid=tk.StringVar(value='0334');path=tk.StringVar();status=tk.StringVar(value='Sẵn sàng. Nhập ID hoặc chọn ảnh từ máy.');images=[]
    ttk.Label(root,text='FishCBIR  |  TÌM KIẾM ẢNH CÁ',font=('Segoe UI',18,'bold')).pack(anchor='w',padx=16,pady=(12,3))
    ttk.Label(root,text='951 chiều  •  1.000 ảnh  •  Màu sắc + hình dạng + kết cấu',font=('Segoe UI',10)).pack(anchor='w',padx=16)
    bar=ttk.Frame(root,padding=10);bar.pack(fill='x');ttk.Label(bar,text='Mã ảnh').pack(side='left');ttk.Entry(bar,textvariable=iid,width=8).pack(side='left',padx=6)
    def browse():
        v=filedialog.askopenfilename(filetypes=[('Ảnh','*.png *.jpg *.jpeg *.bmp *.webp'),('Tất cả','*.*')]);
        if v:path.set(v)
    ttk.Button(bar,text='Chọn ảnh ngoài',command=browse).pack(side='left',padx=4);ttk.Button(bar,text='Dùng ID',command=lambda:path.set('')).pack(side='left',padx=4)
    ttk.Label(root,textvariable=path,wraplength=1030).pack(anchor='w',padx=16)
    body=ttk.Frame(root,padding=(12,0));body.pack(fill='both',expand=True)
    ttk.Label(root,textvariable=status,wraplength=1050).pack(fill='x',padx=16,pady=8)
    def tile(parent,arr,size,caption):
        frame=ttk.Frame(parent);frame.pack(side='left',expand=True,padx=3,pady=5)
        im=ImageTk.PhotoImage(Image.fromarray(arr).resize(size,Image.Resampling.LANCZOS));images.append(im); label=ttk.Label(frame,image=im);label.pack();ttk.Label(frame,text=caption,justify='center').pack()
        def enlarge(_):
            w=tk.Toplevel(root);w.title('Ảnh chi tiết');img=ImageTk.PhotoImage(Image.fromarray(arr).resize((800,400),Image.Resampling.LANCZOS));l=ttk.Label(w,image=img);l.image=img;l.pack()
        label.bind('<Button-1>',enlarge)
    def run():
        try:
            status.set('Đang tìm kiếm...');root.update_idletasks();rgb,mask,rows,meta=search.query(iid.get(),path.get() or None)
            for child in body.winfo_children():child.destroy()
            images.clear(); qf=ttk.LabelFrame(body,text='Ảnh truy vấn | Mặt nạ');qf.pack(fill='x',pady=4)
            tile(qf,rgb,(260,130),'Truy vấn');tile(qf,np.repeat((mask.astype(np.uint8)*255)[...,None],3,axis=2),(260,130),f"Mask {meta['mask_ratio']:.1%} | {meta['mask_status']}")
            results=ttk.LabelFrame(body,text='TOP 5  —  khoảng cách D càng nhỏ càng giống');results.pack(fill='x',pady=6)
            for r in rows:tile(results,search.image(r['image_id']),(180,90),f"#{r['rank']}   ID {r['image_id']}\nD = {r['distance_total']:.4f}\nMàu {r['color']:.3f} | Dáng {r['shape']:.3f}\nKết cấu {r['texture']:.3f}")
            prefix=export(search,rgb,mask,rows,meta);status.set(f"Truy hồi: {meta['query_ms']:.1f} ms | Kết quả tự lưu: outputs/{prefix.name}.* | Bấm ảnh để phóng to")
        except Exception as e:status.set(str(e));messagebox.showerror('Lỗi tìm kiếm',str(e))
    ttk.Button(bar,text='TÌM TOP 5',command=run).pack(side='left',padx=16);root.bind('<Return>',lambda _:run());root.mainloop()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');q=p.add_mutually_exclusive_group();q.add_argument('--query-id');q.add_argument('--query-image',type=Path);p.add_argument('--threshold',type=int,default=245);a=p.parse_args()
    if not 1<=a.threshold<=255:p.error('threshold: 1..255')
    s=Search();print(f'OK: {len(s.ids)} images, {sum(DIM.values())} dimensions, 8 feature groups')
    if a.query_id is not None or a.query_image is not None:
        rgb,mask,rows,meta=s.query(a.query_id,a.query_image,a.threshold);print([(r['image_id'],round(r['distance_total'],5)) for r in rows]);print('Saved:',export(s,rgb,mask,rows,meta))
    elif not a.check:gui(s)
if __name__=='__main__':main()
