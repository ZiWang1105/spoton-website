"""Blur room backgrounds while preserving recorded robot, cue, and table pixels.

The immutable inputs and SAM masks live outside the website repository. Existing
website frames define the approved crop, color treatment, resolution, and timing.
This script changes only the background with a soft Gaussian blur. It never
inpaints, synthesizes, reframes, recolors, or retimes experimental evidence.
"""
import argparse
import glob
import hashlib
import json
import math
import shutil
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

SITE = Path(__file__).resolve().parents[1]
WORK = Path('/home/ziwang/projects/PoolBot/outputs/website_background_blur_20261204')
INVENTORY = SITE / 'assets/background-blur-inventory.json'
REPAIRS = SITE / 'assets/background-blur-repairs.json'
PHONE_BOXES = {
    'kick': [[.805,.354,.39,.323]],
    'r1-n-c30-q45-o30-s2': [[.795,.31,.41,.318]],
    'english-straight': [[.66,.143,.68,.286]],
    'english-left-english': [[.66,.143,.68,.286]],
    'cut-corner-close': [[.845,.14,.07,.28],[.72,.93,.12,.14]],
}
FF = '/home/ziwang/projects/PoolBot/.venv-deploy/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2'
PROMPTS = ('pool table', 'robot', 'pool cue', 'billiard balls', 'net')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def backup(relative):
    destination = WORK / 'original' / relative
    if not destination.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SITE / relative, destination)
    return destination


class Segmenter:
    def __init__(self):
        import torch
        from sam3.model_builder import build_sam3_image_model
        from sam3.model.sam3_image_processor import Sam3Processor
        self.torch = torch
        torch.set_num_threads(4)
        checkpoint = glob.glob('/home/ziwang/.cache/huggingface/hub/models--facebook--sam3/snapshots/*/sam3.pt')[0]
        self.processor = Sam3Processor(build_sam3_image_model(checkpoint_path=checkpoint, load_from_HF=False), confidence_threshold=0.25)

    def __call__(self, bgr, kind=None, relative=None, frame_number=None):
        # Packed masks reduce storage, while segmentation still receives
        # full-resolution frames and preserves small cues in the foreground union.
        h, w = bgr.shape[:2]
        with self.torch.inference_mode(), self.torch.autocast('cuda', dtype=self.torch.bfloat16):
            state = self.processor.set_image(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
            masks, scores = [], {}
            self.last_parts = {}
            for prompt in PROMPTS:
                if prompt == 'robot' and kind in ('head','wrist'):
                    continue
                state = self.processor.set_text_prompt(prompt=prompt, state=state)
                scores[prompt] = state['scores'].float().cpu().tolist()
                if len(state['scores']):
                    raw_masks = state['masks'].squeeze(1).cpu().numpy() > 0
                    if prompt == 'robot':
                        raw_masks = raw_masks[[int(state['scores'].argmax())]]
                    if prompt == 'pool cue' and kind == 'wrist':
                        # The camera is fixed to the cue. The shaft reaches the
                        # lower center edge. Reject room tripods and stored cues.
                        keep = [m for m in raw_masks if m[int(h*.90):,int(w*.25):int(w*.75)].any()]
                        if not keep:
                            continue
                        raw_masks = np.array(keep)
                    part = np.any(raw_masks, axis=0).astype(np.uint8)
                    if prompt == 'pool table':
                        # Semantic table masks exclude balls as separate objects.
                        # Fill internal small holes, preserving all observed balls.
                        inverse = (1 - part).astype(np.uint8)
                        count, labels, stats, _ = cv2.connectedComponentsWithStats(inverse)
                        for label in range(1, count):
                            x, y, bw, bh, area = stats[label]
                            interior = x > 0 and y > 0 and x+bw < w and y+bh < h
                            if interior and area < .025*w*h:
                                part[labels == label] = 1
                        # Include fiducials and rail inserts excluded as separate
                        # objects, including notches touching the frame boundary.
                        diameter = max(5, int(min(h,w)*.09) | 1)
                        part = cv2.morphologyEx(part, cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(diameter,diameter)))
                    # A tabletop/rail filling most of a scanline is continuous.
                    # Fill marker notches without bridging sparse table legs.
                    if prompt == 'pool table':
                        for row in np.flatnonzero(part.sum(axis=1) > w*.65):
                            xs=np.flatnonzero(part[row])
                            part[row,xs[0]:xs[-1]+1]=1
                    self.last_parts[prompt] = part.copy()
                    masks.append(part)
            boxes=list(PHONE_BOXES.get(Path(relative).stem if relative else '', []))
            if relative == 'assets/video/gallery/kick.mp4' and frame_number is not None and frame_number >= 144:
                boxes += [[.70,.28,.60,.52],[.365,.19,.32,.35]]
            for box in boxes:
                self.processor.reset_all_prompts(state)
                state = self.processor.add_geometric_prompt(box=box, label=True, state=state)
                if len(state['scores']):
                    best = int(state['scores'].argmax())
                    masks.append((state['masks'].squeeze(1).cpu().numpy()[best] > 0).astype(np.uint8))
            if kind == 'head':
                self.processor.reset_all_prompts(state)
                state = self.processor.add_geometric_prompt(box=[.865,.91,.22,.18], label=True, state=state)
                if len(state['scores']):
                    best = int(state['scores'].argmax())
                    if float(state['scores'][best]) > .7:
                        masks.append((state['masks'].squeeze(1).cpu().numpy()[best] > 0).astype(np.uint8))
        if not masks:
            return np.zeros((h, w), np.uint8), scores
        mask = np.any(masks, axis=0).astype(np.uint8)
        # Fill tiny internal segmentation holes but retain holes between arms.
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        return mask, scores


def protect_thin_cue(frame, foreground, relative):
    """Track the raised cue in the navigation shot's narrow upper-left region."""
    if relative != 'assets/video/walk/nav.mp4':
        return foreground
    h, w = frame.shape[:2]
    x0, x1, y1 = int(w*.30), int(w*.50), int(h*.215)
    gray = cv2.cvtColor(frame[:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 15, 45)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=35,
                            minLineLength=int(y1*.55), maxLineGap=12)
    candidates=[]
    if lines is not None:
        for x,y,xx,yy in lines[:,0]:
            if abs(yy-y) > 5*max(1,abs(xx-x)):
                candidates.append((abs(yy-y),x,y,xx,yy))
    if candidates:
        _,x,y,xx,yy=max(candidates)
        slope=(xx-x)/(yy-y)
        upper=int(round(x0+x-y*slope))
        lower=int(round(x0+x+(y1-y)*slope))
        foreground=foreground.copy()
        cv2.line(foreground,(upper,0),(lower,y1),1,max(5,int(w*.005)))
    else:
        raise RuntimeError('Navigation cue line was not detected')
    return foreground


def protect_manual(mask, relative, frame_number=None):
    """Preserve manually audited thin mount parts missed by text segmentation."""
    if not REPAIRS.exists():
        return mask
    data=json.loads(REPAIRS.read_text())
    item=data.get(Path(relative).name, data.get(relative))
    if not item:
        return mask
    mask=mask.copy()
    polygons=list(item.get('polygons',[]))
    for patch in item.get('frame_polygons',[]):
        if frame_number is not None and patch['start'] <= frame_number <= patch['end']:
            polygons += patch['polygons']
    for polygon in polygons:
        cv2.fillPoly(mask,[np.rint(polygon).astype(np.int32)],1)
    return mask


def composite(frame, foreground):
    h, w = frame.shape[:2]
    if foreground.shape != (h, w):
        foreground = cv2.resize(foreground.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    # Protect the foreground edge, then feather outward. No whole-frame grading.
    radius = max(2, int(round(max(h, w) * 0.003)))
    foreground = cv2.dilate(foreground, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*radius+1, 2*radius+1)))
    a = cv2.GaussianBlur(foreground.astype(np.float32), (0, 0), max(1.1, radius/2))[..., None]
    a[foreground[..., None] > 0] = 1.0
    scale = min(1.0, 512/max(h,w))
    small = cv2.resize(frame, (max(1,round(w*scale)),max(1,round(h*scale))), interpolation=cv2.INTER_AREA)
    blur = cv2.resize(cv2.GaussianBlur(small, (0, 0), max(9,max(h,w)*.022)*scale), (w,h), interpolation=cv2.INTER_LINEAR)
    return np.rint(frame.astype(np.float32)*a + blur.astype(np.float32)*(1-a)).astype(np.uint8)


def video_mask(segmenter, item, step_seconds=0.4):
    relative=item['path']; source=backup(relative)
    dest=WORK/'masks'/(relative.replace('/','__')+'.npz');dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():return dest
    c=cv2.VideoCapture(str(source));n=int(c.get(cv2.CAP_PROP_FRAME_COUNT));fps=c.get(cv2.CAP_PROP_FPS)
    ids=sorted(set(range(0,n,max(1,int(round(fps*step_seconds)))))|{n-1})
    masks=[];scores=[];h=w=None
    for k in ids:
        c.set(cv2.CAP_PROP_POS_FRAMES,k);ok,f=c.read()
        if not ok:raise RuntimeError(f'Cannot read {relative} frame {k}')
        m,s=segmenter(f,item.get('kind'),item['path'],k);h,w=m.shape;masks.append(np.packbits(m));scores.append(s)
        if not m.any():print('EMPTY_FOREGROUND', relative, k, flush=True)
    c.release()
    np.savez_compressed(dest,frames=np.array(ids),masks=np.array(masks),shape=np.array([h,w]))
    dest.with_suffix('.json').write_text(json.dumps(dict(path=relative,frames=ids,scores=scores),indent=2))
    return dest


def mask_at(data, frame_number):
    ids=data['frames'];i=int(np.searchsorted(ids,frame_number));h,w=data['shape'];
    lo=max(0,min(len(ids)-1,i-1));hi=max(0,min(len(ids)-1,i))
    # Union adjacent keyframes protects moving arm/cue edges, with no flickering
    # disappearance from an isolated failed semantic detection.
    m=np.unpackbits(data['masks'][lo])[:h*w].reshape(h,w)
    if hi!=lo:m|=np.unpackbits(data['masks'][hi])[:h*w].reshape(h,w)
    if 'fixed_cue' in data:
        m |= np.unpackbits(data['fixed_cue'])[:h*w].reshape(h,w)
    return m


def render(item):
    relative=item['path'];source=backup(relative);dest=SITE/relative
    masks=np.load(WORK/'masks'/(relative.replace('/','__')+'.npz'))
    cap=cv2.VideoCapture(str(source));fps=cap.get(cv2.CAP_PROP_FPS);n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    temp=dest.with_name(dest.stem+'.background-tmp.mp4')
    command=[FF,'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','medium','-crf','16','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    sample_ids=set([0,n//4,n//2,3*n//4,n-1]);samples=[]
    for k in range(n):
        ok,f=cap.read()
        if not ok:raise RuntimeError(f'Missing frame {k} in {relative}')
        m=protect_thin_cue(f,mask_at(masks,k),relative);m=protect_manual(m,relative,k);g=composite(f,m)
        if k in sample_ids:samples.append((f,g,m,k))
        proc.stdin.write(g.tobytes())
    cap.release();proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError('Video encode failed')
    chk=cv2.VideoCapture(str(temp));check=(int(chk.get(cv2.CAP_PROP_FRAME_COUNT)),chk.get(cv2.CAP_PROP_FPS),int(chk.get(cv2.CAP_PROP_FRAME_WIDTH)),int(chk.get(cv2.CAP_PROP_FRAME_HEIGHT)));chk.release()
    if check!=(n,fps,w,h):raise RuntimeError(f'Metadata mismatch {relative}: {check} != {(n,fps,w,h)}')
    temp.replace(dest)
    qa=WORK/'qa'/(relative.replace('/','__')+'.jpg');qa.parent.mkdir(parents=True,exist_ok=True)
    sheet(samples,qa)
    return dict(path=relative,input_sha256=digest(source),output_sha256=digest(dest),width=w,height=h,fps=fps,frames=n,duration_s=n/fps,mask_keyframes=len(masks['frames']),qa=str(qa))


def sheet(samples,path):
    thumbw,thumbh=384,300
    out=Image.new('RGB',(thumbw*3,thumbh*len(samples)),(245,245,245));draw=ImageDraw.Draw(out)
    for row,(before,after,mask,k) in enumerate(samples):
        overlay=before.copy();overlay[mask>0]=(before[mask>0].astype(np.float32)*.55+np.array([25,210,90])*.45).astype(np.uint8)
        for col,(frame,title) in enumerate([(before,'Before'),(after,'Blurred background'),(overlay,'Protected foreground')]):
            im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));im.thumbnail((thumbw-10,thumbh-28));x=col*thumbw+(thumbw-im.width)//2;y=row*thumbh
            out.paste(im,(x,y+25));draw.text((col*thumbw+6,y+4),f'{title}: frame {k}',fill='black')
    path.parent.mkdir(parents=True,exist_ok=True);out.save(path,quality=92)


def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['trial','masks','render','posters','wristcue']);p.add_argument('--only',nargs='*');args=p.parse_args()
    inventory=json.loads(INVENTORY.read_text());videos=[x for x in inventory if x['media']=='video' and x['kind']!='schematic']
    if args.only:videos=[x for x in videos if Path(x['path']).stem in args.only]
    WORK.mkdir(parents=True,exist_ok=True)
    if args.action=='trial':
        segmenter=Segmenter();samples=[]
        for item in videos:
            cap=cv2.VideoCapture(str(backup(item['path'])));k=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)*.35);cap.set(cv2.CAP_PROP_POS_FRAMES,k);ok,f=cap.read();cap.release()
            m,s=segmenter(f,item.get('kind'),item['path']);m=protect_thin_cue(f,m,item['path']);g=composite(f,m);samples.append((f,g,m,k));print(item['path'],s,flush=True)
            target=WORK/'trial'/(Path(item['path']).stem+'.png');target.parent.mkdir(parents=True,exist_ok=True);cv2.imwrite(str(target),g);cv2.imwrite(str(target.with_name(target.stem+'-mask.png')),m*255)
        sheet(samples,WORK/'trial/contact-sheet.jpg')
    elif args.action=='masks':
        segmenter=Segmenter()
        for i,item in enumerate(videos):
            t=time.time();path=video_mask(segmenter,item);print(i+1,len(videos),item['path'],round(time.time()-t,1),flush=True)
    elif args.action=='wristcue':
        segmenter=Segmenter()
        for item in videos:
            if item['kind'] != 'wrist':continue
            relative=item['path'];source=backup(relative)
            cap=cv2.VideoCapture(str(source));k=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)*.35);cap.set(cv2.CAP_PROP_POS_FRAMES,k);ok,f=cap.read();cap.release()
            segmenter(f,'wrist',relative);cue=segmenter.last_parts.get('pool cue')
            if cue is None:raise RuntimeError('Fixed cue not detected: '+relative)
            dest=WORK/'masks'/(relative.replace('/','__')+'.npz');data=dict(np.load(dest));data['fixed_cue']=np.packbits(cue);np.savez_compressed(dest,**data)
            print(relative,'fixed cue pixels',int(cue.sum()),flush=True)
    elif args.action=='render':
        result=[]
        for i,item in enumerate(videos):
            t=time.time();result.append(render(item));print(i+1,len(videos),item['path'],round(time.time()-t,1),flush=True)
        target=SITE/'assets/background-blur-videos.json'
        old=json.loads(target.read_text()) if target.exists() else dict(operation='Soft Gaussian blur outside the recorded billiards table, robot, and cue. Original crop, colors, dimensions, frame counts, and frame rates preserved.',mask_model='SAM3',prompts=list(PROMPTS),backup_root=str(WORK/'original'),videos=[],posters=[])
        merged={x['path']:x for x in old['videos']};merged.update({x['path']:x for x in result});old['videos']=list(merged.values());target.write_text(json.dumps(old,indent=2)+'\n')
    elif args.action=='posters':
        segmenter=Segmenter();result=[]
        images=[x for x in inventory if x['media']=='image' and x.get('kind')=='poster']
        if args.only:images=[x for x in images if Path(x['path']).stem in args.only]
        for item in images:
            relative=item['path'];source=backup(relative);f=cv2.imread(str(source));m,s=segmenter(f,relative=relative);m=protect_manual(m,relative);g=composite(f,m);Image.fromarray(cv2.cvtColor(g,cv2.COLOR_BGR2RGB)).save(SITE/relative,'WEBP',lossless=True)
            result.append(dict(path=relative,input_sha256=digest(source),output_sha256=digest(SITE/relative),width=f.shape[1],height=f.shape[0]));print(relative,s,flush=True)
        target=SITE/'assets/background-blur-videos.json';old=json.loads(target.read_text());merged={x['path']:x for x in old['posters']};merged.update({x['path']:x for x in result});old['posters']=list(merged.values());target.write_text(json.dumps(old,indent=2)+'\n')

if __name__=='__main__':main()
