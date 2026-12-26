var images = [];     // list of image names from the server
var position = 0;    // which image we are looking at (0 = first)
var labels = {};     // image name -> "pf" / "pv" / "others"
var start_x=0;
var start_y=0;
var end_x=0;
var end_y=0;
var mousedrag= false;
var current_pic = null;
var final_pic=null;
var boxes = [];
var net_boxes=[];
var scale=0;
var flag=-1
var gt_boxes=0;
var pred_boxes=0;
var selected= -1
var metric=0
var mode='null'
var downloadable_file=[]
var ai_on = true;
var bbox_pred={}

async function uploadJSON(files){
  var response= await fetch('/visualize_results',     {method: "POST",
    headers: { "Content-Type": "application/json" },
    body: files})
  
  var result= await response.text()
}


async function uploadAnnots(files){
  var response= await fetch('/upload_json', {method: 'POST',
    headers: { "Content-Type": "application/json" },
    body: files})
  }


// Send the chosen files to the server
async function uploadFiles(files) {
  console.log('Requesting upload files..')
  var formData = new FormData();
  for (var i = 0; i < files.length; i++) {
    formData.append("files", files[i]);
  }
  mode=document.getElementById("modeBadgeText").textContent
  formData.append('mode', mode)
  formData.append('ai_mode', ai_on)
  document.getElementById("message").textContent = "Uploading...";
  var response = await fetch("/upload", { method: "POST", body: formData });
  if (response.ok) {
    console.log("Files uploaded successfully!");
} else {
    console.error("Upload failed:", response.status);
}

  var data = await response.json();
  images = data.images;
  for (i=0; i<images.length; i++){
    downloadable_file.push({[images[i]]:0})
  }
  document.getElementById("uploadBox").hidden = true;
  document.getElementById("annotateBox").hidden = false;
  showImage();
}

// upload annotated boxes from server
async function upload_boxes(name) {
  console.log('AI mode', ai_on)
  var formData= new FormData();
  mode=document.getElementById("modeBadgeText").textContent

  formData.append('img_name',name)
  formData.append('ai_mode', ai_on)
  formData.append('mode', mode)
  console.log('Image name', name)
  var response = await fetch("/upload_boxes", { method: "POST", body: formData });
  var result= await response.json()
  if (name != images[position]) { return; }
  var coords=result[0]
  labels= result[1]
  metric= result[2]
  gt_boxes= result[3]
  pred_boxes= result[4]
  ai_on= result[5]
  bbox_pred= result[6]
  console.log('bboxes', coords)
  console.log('labels', labels)
  console.log('conf scores', bbox_pred)
  console.log('pred boxes', pred_boxes)

  document.getElementById("accuracy_score").textContent= metric
  document.getElementById("gt_boxes").textContent=gt_boxes
  document.getElementById("pred_boxes").textContent= pred_boxes
  boxes=[]
  for (i=0; i< coords.length; i++){
    var b= coords[i]
    boxes.push({ x: b[0], y: b[1], w: b[2], h: b[3]});
  }  
  if (selected != -1 && boxes[selected]) { net_boxes = {...boxes[selected]}; }
  draw_bboxes();
  updateCounts();
}

async function createBoxes() {
  var name = images[position];
  mode=document.getElementById("modeBadgeText").textContent

  console.log('Creating box for image', name, 'box coords', net_boxes)
  var response= await fetch("/create_boxes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: name, boxes: net_boxes, action:'add', mode:mode, ai_mode: ai_on })
  });
  var result= await response.json()
  metric= result[0]
  gt_boxes= result[1]
  pred_boxes= result[2]
  bbox_pred= result[3]
  console.log('conf scores', bbox_pred)

  updateCounts();
  upload_boxes(name)

}

// Draw on Canvas
function drawOnCanvas(url) {
  var canvas = document.getElementById("photo");
  var ctx = canvas.getContext("2d");
  var pic = new Image();
  pic.onload = function () {
    canvas.width = pic.width;
    canvas.height = pic.height;
    ctx.drawImage(pic, 0, 0);
    current_pic=pic;

  };
  pic.src = url;
}
// Set up Image on Canvas
function showImage() {
  var photo = document.getElementById("photo");
  var counter = document.getElementById("counter");
  var tag = document.getElementById("tag");

  if (position >= images.length) {
    counter.textContent = "All done! Download your baskets below.";
    photo.style.display = "none";
    tag.textContent = "";
    document.getElementById("downloadBtn").hidden = false;
  } else {
    var name = images[position];
    counter.textContent = "Image " + (position + 1) + " of " + images.length;
    drawOnCanvas("/img/" + encodeURIComponent(name));
    photo.style.display = "";
    upload_boxes(name)
    document.getElementById("downloadBtn").hidden = true;

  }
}

// Count how many images are in each basket
function updateCounts() {
  var RBC = 0;
  var WBC = 0;
  var pF=0;
  var pV=0;
  var spF=0;
  var spV=0;
  var gpF=0;
  var gpV=0;
  var plts=0;
  var Parasite=0


  for (var name in labels) {
    if (labels[name] == "RBC") { RBC = RBC + 1; }
    else if (labels[name] == "WBC") { WBC = WBC + 1; }
    else if (labels[name]=='pRBC (Pf)'){pF= pF+1}
    else if (labels[name]=='pRBC (Pv)'){pV= pV+1}
    else if (labels[name]=='Schizont (Pf)'){spF= spF+1}
    else if (labels[name]=='Schizont (Pv)'){spV= spV+1}
    else if (labels[name]=='Gametocyte (Pf)'){gpF= gpF+1}
    else if (labels[name]=='Gametocyte (Pv)'){gpV= gpV+1}
    else if (labels[name]=='Platelet'){plts= plts+1}
    else if (labels[name]=='Parasite'){Parasite= Parasite+1}


  }

  console.log('WBC', WBC)
  document.getElementById("count_RBC").textContent = RBC;
  document.getElementById("count_WBC").textContent = WBC;
  document.getElementById("count_pRBC_Pf").textContent = pF;
  document.getElementById("count_pRBC_Pv").textContent = pV;
  document.getElementById("count_pRBC_Spf").textContent = spF;
  document.getElementById("count_pRBC_Spv").textContent = spV;
  document.getElementById("count_pRBC_Gpf").textContent = gpF;
  document.getElementById("count_pRBC_Gpv").textContent = gpV;
  document.getElementById("count_platelet").textContent = plts;
  document.getElementById("count_parasite").textContent = Parasite;
  document.getElementById("count_pRBC").textContent = pF+ pV+ spF+ spV+ gpF+ gpV;



  document.getElementById("count_cells").textContent= gt_boxes- Parasite
    document.getElementById("accuracy_score").textContent= ai_on ? metric : "-"
  document.getElementById("gt_boxes").textContent= gt_boxes
  // document.getElementById("pred_boxes").textContent= (ai_on && !mode.includes('Classification')) ? pred_boxes : "-"
  document.getElementById("pred_boxes").textContent= (ai_on) ? pred_boxes : "-"

  downloadable_file[position][images[position]]= metric

  var percent = 100 * position / images.length;
  document.getElementById("barInner").style.width = percent + "%";
}

async function labelImage(x){
  
  var name= images[position]
  console.log('Updating image',name, 'Update', x)
  mode=document.getElementById("modeBadgeText").textContent

   var response= await fetch("/create_boxes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: name, boxes: [net_boxes], action: Array.isArray(x) ? 'resize' : (x === 'delete' ? 'delete' : 'label'), class_label:x, mode:mode, ai_mode:ai_on })
  });
  boxes=[]
  if (x === 'delete') { selected = -1; }
  labels={}
  upload_boxes(name)
   }

function goNext() {
  if (position < images.length) { position = position + 1; }
  boxes=[];
  selected=-1;
  var name= images[position]
  showImage();
  
}

function goPrevious() {
  if (position > 0) { position = position - 1; }
  boxes=[];
  selected=-1;
  var name= images[position]
  showImage();
}

// Draw bboxes on the canvas
function draw_bboxes(){




const colors = {
    "RBC": "#00C853",
    "WBC": "#0a5ceb",
    "pRBC": "#FF1744",
    "pRBC (Pf)": "#FF6D00",
    "pRBC (Pv)": "#D50000",
    "Schizont (Pf)": "#E040FB",
    "Schizont (Pv)": "#AA00FF",
    "Gametocyte (Pf)": "#FFD600",
    "Gametocyte (Pv)": "#00B8D4",
    "corrections": "#FF4081",
    "cell": "#76FF03",
    'Platelet':"#ff03ea",
    'Parasite':"#03ffd5"
};

var ctx = document.getElementById("photo").getContext("2d");
ctx.drawImage(current_pic, 0, 0);
scale = ctx.canvas.width / ctx.canvas.clientWidth;
ctx.lineWidth = 1*scale;
ctx.font = "25px Arial";
for (var i = 0; i < boxes.length; i++) {
  var b = boxes[i];
  ctx.strokeStyle = colors[labels[i]];

    ctx.fillStyle = (i == selected) ? "yellow" : "black";   
  ctx.fillText(bbox_pred[i], b.x, b.y - 4);
  ctx.strokeRect(b.x , b.y , b.w , b.h );

}

if (selected != -1 && boxes[selected]) {
  var s = boxes[selected];
  var h = 6 * scale;
  ctx.fillStyle =(flag==-1)?"black" :"yellow";
  var corners = [[s.x, s.y], [s.x +s.w, s.y], [s.x, s.y+ s.h], [s.x+ s.w, s.y+ s.h]];
  for (var c = 0; c < corners.length; c++) {
    ctx.fillRect(corners[c][0] - h, corners[c][1] - h, 2 * h, 2 * h);
  }
  if (mode=='Classification mode' | mode=='Detection mode'){
  document.querySelectorAll(".labels .btn").forEach(btn => {
    btn.hidden = false;
})};
}
ctx.strokeStyle = "black";
ctx.strokeRect(start_x * scale, start_y * scale, (end_x - start_x) * scale, (end_y - start_y) * scale);
}

document.getElementById("photo").addEventListener("mousedown", function (event) {
  if (mode.includes('visualization')){return;}
  start_x= event.offsetX;
  start_y= event.offsetY;
  scale = this.width / this.clientWidth;
  flag= boxAt(start_x*scale, start_y*scale)
  selected=flag;
  if (flag!=-1){mousedrag=false;
    end_x= start_x
    end_y=start_y
  draw_bboxes()
}
if (flag==-1){mousedrag=true
    selected=-1
    document.querySelectorAll(".labels .btn").forEach(btn => {
    btn.hidden = true;
});
}
if (flag!=-1){
  selected= flag
  net_boxes= boxes[selected]
}
});

document.getElementById("photo").addEventListener("mouseup", function (event) {
  if (mode.includes('visualization')){return;}
  end_x= event.offsetX
  end_y= event.offsetY;
  if (flag !=-1){
    selected= flag;
    flag=-1; 
    return;}

  if (start_x==end_x || start_y==end_y){
    net_boxes=[];
    mousedrag=false;
    selected=-1;
    draw_bboxes()
    return;
  }
  net_boxes=[]
  // var nb = { x1: Math.min(start_x,end_x)*scale, y1: Math.min(start_y,end_y)*scale, x2: Math.max(start_x,end_x)*scale, y2: Math.max(start_y,end_y)*scale };
  
  var cx1 = Math.min(start_x,end_x)*scale, cy1 = Math.min(start_y,end_y)*scale, cx2 = Math.max(start_x,end_x)*scale, cy2 = Math.max(start_y,end_y)*scale;
  var nb = { x: cx1, y: cy1, w: cx2 - cx1, h: cy2 - cy1 };
  
  
  if (nb.w < 20 || nb.h < 20) { mousedrag=false; start_x=start_y=end_x=end_y=0; draw_bboxes(); return; }
  boxes.push(nb);
  net_boxes.push({ ...nb });
  createBoxes();
  net_boxes=[];
  mousedrag=false;
  start_x=0; start_y=0; end_x=0; end_y=0; 
});

document.getElementById("photo").addEventListener("mousemove", function (event) {
  if (!mousedrag) { return; }
  if (event.buttons !== 1) { mousedrag = false; start_x = start_y = end_x = end_y = 0; return; }
  if (flag != -1){return;}
  end_x = event.offsetX;
  end_y = event.offsetY;
  
  draw_bboxes();

});

document.addEventListener("keydown", function (event) {
  if (mode.includes('visualization')){return;}
  if (event.key === "Delete" && selected!=-1) {
    net_boxes=boxes[selected]
    labelImage('delete')
  }
});

window.addEventListener("beforeunload", function(event){
 images = [];     // list of image names from the server
 position = 0;    // which image we are looking at (0 = first)
 labels = {};     // image name -> "pf" / "pv" / "others"
 start_x=0;
 start_y=0;
end_x=0;
 end_y=0;
 mousedrag= false;
 current_pic = null;
 final_pic=null;
 boxes = [];
 net_boxes=[];
 scale=0;
 flag=-1
gt_boxes=0;
 pred_boxes=0;
 selected= -1
 metric=0
 mode='null'
 downloadable_file=[]
var response=fetch("/restore_default", {
        method: "POST",
        body: "default",
        keepalive: true
    })

});

document.getElementById("aiToggle").addEventListener("change", function () {
  ai_on=this.checked;
  console.log('AI Mode',ai_on)
});

function boxAt(x, y) {
  for (var i = boxes.length - 1; i >= 0; i--) {
    var b = boxes[i];
    // if (x >= Math.min(b.x1, b.x2) && x <= Math.max(b.x1, b.x2) &&
    //     y >= Math.min(b.y1, b.y2) && y <= Math.max(b.y1, b.y2)) { return i; }


    if (x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) { return i; }
  }
  return -1;
}

async function downloadResults(){
  var response = await fetch("/download", { method: "POST", 
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(downloadable_file)})
}


// ===================== ADDED: corner resize START =====================
// Drag a corner of the selected box to resize it. The selected box in `boxes` is
// changed in place on screen only: no server call, net_boxes / labels untouched.
// Safe to delete this whole block: nothing above depends on it.
// The new x, y, w, h are printed in the console when you let go.
// Every name starts with rs_ so it never clashes with the code above.

var rs_canvas = document.getElementById("photo");
var rs_active = false;   // true while a corner is being dragged
var rs_anchor = null;    // the fixed opposite corner {x, y}
var rs_last = null;      // last result {index, x, y, w, h}

// mouse position in image pixels (same units as boxes), plus the screen-to-image factor s
function rs_point(event) {
  var r = rs_canvas.getBoundingClientRect();
  var s = rs_canvas.width / r.width;
  return { x: (event.clientX - r.left) * s, y: (event.clientY - r.top) * s, s: s };
}

function rs_corners(b) {
  return {
    xs: [b.x, b.x + b.w, b.x, b.x + b.w],
ys: [b.y, b.y, b.y + b.h, b.y + b.h]
  };
}

// which corner (0..3) of the selected box is under the mouse, or -1
function rs_corner(p) {
  if (selected == -1 || !boxes[selected]) { return -1; }
  var c4 = rs_corners(boxes[selected]);
  var reach = 8 * p.s;
  for (var c = 0; c < 4; c++) {
    if (Math.abs(p.x - c4.xs[c]) <= reach && Math.abs(p.y - c4.ys[c]) <= reach) { return c; }
  }
  return -1;
}

// repaint the normal way (the resized box is drawn by draw_bboxes), then add the corner squares
function rs_draw() {
  draw_bboxes();
  var ctx = rs_canvas.getContext("2d");
  var s = rs_canvas.width / rs_canvas.getBoundingClientRect().width;
  var c4 = rs_corners(boxes[selected]);
  ctx.fillStyle = "yellow";
  for (var c = 0; c < 4; c++) {
    ctx.fillRect(c4.xs[c] - 6 * s, c4.ys[c] - 6 * s, 12 * s, 12 * s);
  }
}

// capture phase: runs BEFORE the code above, and stops it from seeing a corner drag
document.addEventListener("mousedown", function (event) {
  if (mode.includes('visualization')){return;}
  if (event.target !== rs_canvas) { return; }
  var p = rs_point(event);
  var c = rs_corner(p);
  if (c == -1) { return; }                    // not a corner: everything works as before

  var c4 = rs_corners(boxes[selected]);
  rs_anchor = { x: c4.xs[3 - c], y: c4.ys[3 - c] };   // opposite corner stays fixed
  rs_active = true;
  net_boxes = {...boxes[selected]};
  event.stopPropagation();
  event.preventDefault();
}, true);

document.addEventListener("mousemove", function (event) {
  if (!rs_active ) { return; }
  event.stopPropagation();
  var p = rs_point(event);
  var x = Math.max(0, Math.min(rs_canvas.width, p.x));    // stay inside the image
  var y = Math.max(0, Math.min(rs_canvas.height, p.y));
  var b = boxes[selected];                                // resize the ORIGINAL box in place


  b.x = Math.min(rs_anchor.x, x);
b.y = Math.min(rs_anchor.y, y);
b.w = Math.abs(x - rs_anchor.x);
b.h = Math.abs(y - rs_anchor.y);
  rs_draw();
}, true);

document.addEventListener("mouseup", function (event) {
  if (!rs_active ) { return; }
  event.stopPropagation();
  rs_active = false;
  var b = boxes[selected];

  var x = Math.round(b.x);
var y = Math.round(b.y);
var w = Math.round(b.w);
var h = Math.round(b.h);
  labelImage([x,y,w,h]);
}, true);
// ===================== ADDED: corner resize END =====================