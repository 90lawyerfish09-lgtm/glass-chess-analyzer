import { Chess } from "https://esm.sh/chess.js@1.4.0";

const game = new Chess();
const boardEl = document.querySelector("#board");
const movesEl = document.querySelector("#moves");
const statusEl = document.querySelector("#status");
const turnLabel = document.querySelector("#turnLabel");
const plyCount = document.querySelector("#plyCount");
let selected = null, legalTargets = [], flipped = false, history = [], cursor = 0, lastMove = null;
const glyphs = { w:{k:"♔",q:"♕",r:"♖",b:"♗",n:"♘",p:"♙"}, b:{k:"♚",q:"♛",r:"♜",b:"♝",n:"♞",p:"♟"} };
const files = "abcdefgh";

function render(){
  boardEl.innerHTML = "";
  const ranks = flipped ? [1,2,3,4,5,6,7,8] : [8,7,6,5,4,3,2,1];
  const cols = flipped ? [...files].reverse() : [...files];
  const board = game.board();
  for(const rank of ranks) for(const file of cols){
    const square = file + rank;
    const piece = game.get(square);
    const el = document.createElement("button");
    el.className = "square " + ((files.indexOf(file)+rank)%2===0?"light":"dark");
    el.type = "button"; el.dataset.square = square; el.setAttribute("aria-label", square);
    if(selected===square) el.classList.add("selected");
    if(legalTargets.includes(square)) el.classList.add("legal");
    if(lastMove && (lastMove.from===square || lastMove.to===square)) el.classList.add("last");
    if(piece){ const span=document.createElement("span"); span.className="piece "+(piece.color==="w"?"white-piece":"black-piece"); span.textContent=glyphs[piece.color][piece.type]; el.append(span); }
    el.addEventListener("click",()=>tapSquare(square));
    boardEl.append(el);
  }
  turnLabel.textContent = game.turn()==="w" ? "White to move" : "Black to move";
  plyCount.textContent = `${cursor} plies`;
  renderMoves();
}
function tapSquare(square){
  const piece = game.get(square);
  if(selected && legalTargets.includes(square)){
    const move = game.move({from:selected,to:square,promotion:"q"});
    if(move){ history=history.slice(0,cursor); history.push(move); cursor=history.length; lastMove=move; }
    selected=null; legalTargets=[]; render(); updateStatus(); return;
  }
  if(piece && piece.color===game.turn()){
    selected=square; legalTargets=game.moves({square,verbose:true}).map(m=>m.to);
  }else{selected=null;legalTargets=[];}
  render();
}
function renderMoves(){
  if(!history.length){movesEl.innerHTML='<p class="muted">Your moves will appear here.</p>';return;}
  movesEl.innerHTML="";
  for(let i=0;i<history.length;i+=2){
    const row=document.createElement("div"); row.className="move-row";
    const n=document.createElement("span"); n.className="move-num"; n.textContent=(i/2+1)+".";
    const w=document.createElement("span"); w.className="move-san"+(cursor===i+1?" active":""); w.textContent=history[i].san; w.onclick=()=>jump(i+1);
    const b=document.createElement("span"); b.className="move-san"+(cursor===i+2?" active":""); b.textContent=history[i+1]?.san||""; if(history[i+1])b.onclick=()=>jump(i+2);
    row.append(n,w,b); movesEl.append(row);
  }
}
function jump(n){ game.reset(); for(let i=0;i<n;i++)game.move(history[i]); cursor=n; lastMove=n?history[n-1]:null; selected=null;legalTargets=[];render();updateStatus(); }
function updateStatus(){ statusEl.textContent=game.isCheckmate()?"Checkmate.":game.isDraw()?"Draw.":game.isCheck()?"Check.":"Tap a piece, then tap its destination."; }
function importPgn(text){
  try{
    game.reset(); game.loadPgn(text);
    history=game.history({verbose:true}); cursor=history.length;
    const finalFen=game.fen(); game.reset(); for(const m of history)game.move(m);
    lastMove=history.at(-1)||null; selected=null;legalTargets=[];render();updateStatus();
    statusEl.textContent=`Imported ${history.length} half-moves successfully.`;
  }catch(e){statusEl.textContent="Could not read that PGN. Check that it is valid and try again.";}
}
document.querySelector("#loadPgnBtn").onclick=()=>importPgn(document.querySelector("#pgnInput").value);
document.querySelector("#pgnFile").onchange=async e=>{const f=e.target.files[0];if(f) {const t=await f.text();document.querySelector("#pgnInput").value=t;importPgn(t);}};
document.querySelector("#firstBtn").onclick=()=>jump(0);
document.querySelector("#prevBtn").onclick=()=>jump(Math.max(0,cursor-1));
document.querySelector("#nextBtn").onclick=()=>jump(Math.min(history.length,cursor+1));
document.querySelector("#lastBtn").onclick=()=>jump(history.length);
document.querySelector("#flipBtn").onclick=()=>{flipped=!flipped;render();};
document.querySelector("#resetBtn").onclick=()=>{game.reset();history=[];cursor=0;lastMove=null;selected=null;legalTargets=[];render();updateStatus();};
document.addEventListener("keydown",e=>{if(e.key==="ArrowLeft")jump(Math.max(0,cursor-1));if(e.key==="ArrowRight")jump(Math.min(history.length,cursor+1));});
render();updateStatus();

let installPrompt;
const installBtn=document.querySelector("#installBtn");
window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();installPrompt=e;installBtn.hidden=false;});
installBtn.onclick=async()=>{if(!installPrompt)return;installPrompt.prompt();await installPrompt.userChoice;installPrompt=null;installBtn.hidden=true;};
if("serviceWorker" in navigator) window.addEventListener("load",()=>navigator.serviceWorker.register("./sw.js").catch(()=>{}));
