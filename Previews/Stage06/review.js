'use strict';
const get=id=>document.getElementById(id);
const reel=get('reel'),viewer=get('viewer'),scrub=get('scrub'),curtain=get('curtain');
const names=['黎明','日出','正午','日落','夜晚'];
const labels=['Dawn','Sunrise','Noon','Sunset','Night'];
const media=labels.map((name,i)=>i===2?'../Stage05/03_Noon_1080p_Preview_768x432_LoopB.mp4':
    './0'+(i+1)+'_'+name+'_1080p_Preview_768x432_LoopA.mp4');
const modes=[...document.querySelectorAll('[data-mode]')].filter(b=>b.tagName==='BUTTON');
const selection={A:1,B:3}, slots=['A','B'];
const main=['left','right'].map(id=>get(id).querySelector('canvas').getContext('2d',{alpha:false}));
const sheet=document.createElement('canvas');
sheet.width=3840;
sheet.height=432;
const source=sheet.getContext('2d',{alpha:false});
let mode='pair', frame=0, seeking=null, resume=false, ready=false;
const pressed=(node,flag)=>node.setAttribute('aria-pressed',String(flag));
const icon=(node,id)=>node.querySelector('use').setAttribute('href','#'+id);
const thumbs=names.map((name,i)=>{
    const box=document.createElement('div');
    box.innerHTML='<button class="preview" aria-label="单独查看'+name+'"><canvas width="384" height="216"></canvas></button>'+
      '<div class="caption"><a href="'+media[i]+'" target="_blank" rel="noopener" title="打开'+name+' MP4">'+name+
      '<small>'+labels[i].toUpperCase()+'</small><svg><use href="#arrow"/></svg></a><div class="choices">'+
      slots.map(slot=>'<button class="'+slot+'" aria-label="将'+name+'设为画面 '+slot+'">'+slot+'</button>').join('')+'</div></div>';
    get('strip').appendChild(box);
    const thumb=box.querySelector('.preview');
    thumb.onclick=()=>choose(i);
    slots.forEach(slot=>{
        get('select'+slot).add(new Option(name,i));
        box.querySelector('.'+slot).onclick=()=>assign(slot,i,true);
    });
    return {box,thumb,ctx:box.querySelector('canvas').getContext('2d',{alpha:false})};
});
// Every view samples the very same decoded video frame, including during a seek.
function paint(ctx,i) {
    ctx.drawImage(sheet,i*768,0,768,432,0,0,ctx.canvas.width,ctx.canvas.height);
}
function draw() {
    if (!ready||reel.readyState<2) return;
    source.drawImage(reel,0,0);
    paint(main[0],selection.A);
    if (mode!=='single') paint(main[1],selection.B);
    thumbs.forEach(({ctx},i)=>paint(ctx,i));
}
function update() {
    viewer.dataset.mode=mode;
    modes.forEach(b=>pressed(b,b.dataset.mode===mode));
    slots.forEach(slot=>{
        const i=selection[slot];
        get('title'+slot).textContent=names[i];
        get('select'+slot).value=i;
    });
    get('swapBtn').disabled=mode==='single';
    thumbs.forEach(({box,thumb},i)=>{
        const a=selection.A===i,b=mode!=='single'&&selection.B===i;
        pressed(thumb,a||b);
        thumb.className='preview'+(a?' A':b?' B':'');
        pressed(box.querySelector('.choices .A'),a);
        pressed(box.querySelector('.choices .B'),b);
    });
    draw();
}
function assign(slot,i,compare=false) {
    const other=slot==='A'?'B':'A';
    if(selection[other]===i) selection[other]=selection[slot];
    selection[slot]=i;
    if(compare&&mode==='single')mode='pair';
    update();
}
function choose(i) {
    mode='single';assign('A',i);
    if (matchMedia('(max-width:630px)').matches) document.querySelector('.toolbar').scrollIntoView();
}
modes.forEach(b=>b.onclick=()=>{mode=b.dataset.mode;update()});
slots.forEach(slot=>get('select'+slot).onchange=e=>assign(slot,+e.target.value));
get('swapBtn').onclick=()=>assign('A',selection.B);
get('grayBtn').onclick=()=>pressed(get('grayBtn'),document.body.classList.toggle('gray'));
curtain.oninput=()=>viewer.style.setProperty('--divider',curtain.value+'%');
const screenButton=get('fullBtn');
if(!document.fullscreenEnabled)screenButton.hidden=true;
screenButton.onclick=async()=>{
    try{
        if(document.fullscreenElement)await document.exitFullscreen();
        else await document.documentElement.requestFullscreen();
    }catch{screenButton.hidden=true}
};
document.onfullscreenchange=()=>{
    const full=!!document.fullscreenElement;
    screenButton.title=full?'退出全屏':'全屏';
    screenButton.setAttribute('aria-label',screenButton.title);
    icon(screenButton,full?'exit':'full');
};
function display(n) {
    frame=Math.min(191,Math.max(0,n));
    scrub.value=frame;
    scrub.style.setProperty('--progress',(100*frame/191)+'%');
    scrub.setAttribute('aria-valuetext','第 '+(frame+1)+' 帧');
    get('time').textContent=(frame/24).toFixed(2).padStart(5,'0');
    get('frame').textContent=String(frame+1).padStart(3,'0');
}
function transport(){
    const playing=!reel.paused&&!reel.ended;
    document.body.classList.toggle('playing',playing);
    icon(get('toggle'),playing?'pause':'play');
    get('toggle').setAttribute('aria-label',playing?'暂停':'播放');
    get('status').textContent=playing?'同步播放':reel.ended?'播放结束':'已暂停';
}
const notice=(message='')=>{
    get('notice').textContent=message;
    get('notice').hidden=!message;
};
async function play(){
    if(!ready)return;
    try{await reel.play()}catch(e){if(e.name!=='AbortError')notice('点击播放按钮开始预览')}
    transport();
}
function toggle(){
    if(reel.paused) play();
    else reel.pause();
}
function seek(n) {
    if(!ready)return;
    reel.pause();
    seeking=(n+192)%192;
    display(seeking);
    // Aim just inside the frame to avoid rounding down at a sample boundary.
    reel.currentTime=(seeking+.12)/24;
}
function tick(t){
    if(seeking!==null||reel.seeking||!ready)return;
    display(Math.floor(t*24+.0001));
    draw();
}
function presented(_,meta){
    if(!reel.paused)tick(meta.mediaTime);
    reel.requestVideoFrameCallback(presented);
}
function fallback(){
    if(!reel.paused)tick(reel.currentTime);
    requestAnimationFrame(fallback);
}
function loaded(){
    if(ready||reel.readyState<2)return;
    if(reel.videoWidth!==3840||reel.videoHeight!==432||Math.abs(reel.duration-8)>.005){notice('请检查五时段对照视频的尺寸和时长');return}
    ready=true;notice();display(0);draw();transport();
    if(reel.requestVideoFrameCallback)reel.requestVideoFrameCallback(presented);
    else requestAnimationFrame(fallback);
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches)play();
}
reel.onloadeddata=loaded;
reel.oncanplay=()=>{loaded();if(ready)notice()};
reel.onseeked=()=>{
    if(reel.seeking)return;
    seeking=null;
    tick(reel.currentTime);
};
reel.onplay=transport;
reel.onplaying=()=>{notice();transport()};
reel.onpause=()=>{transport();if(seeking===null)tick(reel.currentTime)};
reel.onended=()=>{tick(reel.duration);transport()};
reel.onwaiting=()=>{if(!reel.seeking)notice('正在缓冲…')};
reel.onerror=()=>{ready=false;notice('未能读取对照视频，请保留同目录下的 Review_LoopA.mp4。点击下方时段名称可打开单片。')};
get('toggle').onclick=toggle;
get('back').onclick=()=>seek(frame-1);
get('forward').onclick=()=>seek(frame+1);
get('repeat').onclick=()=>{reel.loop=!reel.loop;pressed(get('repeat'),reel.loop)};
get('speed').onchange=e=>{
    reel.playbackRate=Number(e.target.value);
    get('rate').textContent=reel.playbackRate+'×';
};
scrub.onpointerdown=e=>{resume=!reel.paused;scrub.setPointerCapture(e.pointerId);reel.pause()};
scrub.oninput=()=>seek(Number(scrub.value));
scrub.onlostpointercapture=()=>{if(resume)play();resume=false};
window.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||e.target.matches('select'))return;
    if(e.code==='Space'&&(!e.target.matches('button')||e.target.matches('#back,#forward'))){e.preventDefault();toggle()}
    if(['ArrowLeft','ArrowRight'].includes(e.key)&&e.target!==curtain){
        e.preventDefault();seek(frame+(e.key==='ArrowLeft'?-1:1));
    }
    if(/^[1-5]$/.test(e.key))choose(Number(e.key)-1);
});
update();
if(reel.error)reel.onerror();
else loaded();
