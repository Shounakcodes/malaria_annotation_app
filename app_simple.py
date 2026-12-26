import os
import zipfile, shutil
from flask import Flask, request, jsonify, send_file, send_from_directory, render_template
from inventory import *

app = Flask(__name__)
app.config["MAX_FORM_PARTS"] = 100000   # lets us upload thousands of files at once

IMAGE_FOLDER = "images"                
IMAGE_ENDINGS = (".jpg",'.png', ".jpeg", ".tif", ".tiff")
bug_ENDINGS=['png']

if os.path.exists(IMAGE_FOLDER):
    shutil.rmtree(IMAGE_FOLDER)

if not os.path.exists(IMAGE_FOLDER):
    os.makedirs(IMAGE_FOLDER)


def is_image(filename):
    return filename.lower().endswith(IMAGE_ENDINGS)


# ---------------- show the web page ----------------
@app.route("/")
def home():
    return render_template("index.html")

@app.route('/visualize_results', methods=['POST'])
def visualize_results():
    json_file= request.get_json()
    with open ('annotations_recorded.json', 'w') as f:
        json.dump(json_file,f)
    return 'ok'

@app.route('/upload_json', methods=['POST'])
def upload_json():
    json_file= request.get_json()
    with open ('annotations.json', 'w') as f:
        json.dump(json_file,f)
    return 'ok'

# ---------------- receive uploaded files ----------------
@app.route("/upload", methods=["POST"])
def upload():
    op_mode= request.form.get('mode')
    ai_mode= request.form.get('ai_mode')
    ai_mode= str(ai_mode).lower() == 'true'


    start_out(ai_mode)
    for file in request.files.getlist("files"):
        name = os.path.basename(file.filename)      # just the file name, no folders
        name_ext= file.filename.split('.')[-1].lower()
        if name.lower().endswith(".zip"):
            # a zip: open it and copy every image inside into our folder
            zip_file = zipfile.ZipFile(file)
            for inner_path in zip_file.namelist():
                inner_name = os.path.basename(inner_path)
                if is_image(inner_name) and "__MACOSX" not in inner_path:
                    data = zip_file.read(inner_path)
                    out = open(os.path.join(IMAGE_FOLDER, inner_name), "wb")
                    out.write(data)
                    out.close()

        elif is_image(name):
            print('Processing image in Server', name)
            # a normal image: just save it                
            file.save(os.path.join(IMAGE_FOLDER, name))
            if name_ext in bug_ENDINGS:
                img= plt.imread(os.path.join(IMAGE_FOLDER, name))
                h,w,c= img.shape
                if c==4:
                    img= img[:,:,:-1]
                name_jpg=name.split('.')[0]+ '.jpg'
                plt.imsave(os.path.join(IMAGE_FOLDER, name_jpg), img)
                os.remove(os.path.join(IMAGE_FOLDER, name))
                set_up_annotations(ai_mode, op_mode,name_jpg, IMAGE_FOLDER)
            else:
                set_up_annotations(ai_mode, op_mode,name, IMAGE_FOLDER)

    # reply with the list of all images we now have
    all_images = []
    for name in sorted(os.listdir(IMAGE_FOLDER)):
        if is_image(name):
            all_images.append(name)
    return jsonify(images=all_images)

# ---------------- send one image to the browser ----------------
@app.route("/img/<name>")
def get_image(name):
    return send_from_directory(IMAGE_FOLDER, name)

@app.route('/upload_boxes', methods=['POST'])
def upload_boxes():
    global mode

    data= request.form.get('img_name')
    ai_mode= request.form.get('ai_mode')
    ai_mode= str(ai_mode).lower() == 'true'
    op_mode= request.form.get('mode')

    coords, labels, metric, gt_labels, pred_labels, bbox_pred=extract_boxes_JSON(ai_mode,op_mode, data, IMAGE_FOLDER)
    coords = coords.tolist() if isinstance(coords, np.ndarray) else coords
    labels = labels.tolist() if isinstance(labels, np.ndarray) else labels
    try:
        bbox_pred= [round(float(i),2) for i in bbox_pred]
    except:
        bbox_pred=0
    return jsonify([coords,labels, metric, gt_labels, pred_labels, ai_mode, bbox_pred])

@app.route("/create_boxes", methods=['POST'])
def create_boxes():

    gt_boxes={}
    data = request.get_json()
    gt_boxes[data["name"]] = data["boxes"]
    op_mode= data['mode']
    ai_mode=data['ai_mode']
    try:
        class_label= data['class_label']
        if type(class_label)==str:
            class_label= {'RBC': 3, 'pF': 7,'pV':8,'Schizont pF':4, 'Schizont pV':5,'Gametocyte pF':1, 'Gametocyte pV':2, 'WBC': 6, 'delete':-100, 'corrections':-1, 'cell':0,'Platelet':9, 'Parasite':11}[class_label]
        else:
            class_label=[int(i) for i in class_label]
    except:
        print('Class label not assigned, using RBC')
        class_label=3
    print('new label', class_label)

    mAP_50, gt_labels, pred_labels, bbox_pred=create_boxes_JSON(ai_mode, op_mode,gt_boxes, IMAGE_FOLDER, label=class_label,action=data.get("action", "add"))

    try:
        bbox_pred= [round(float(i),2) for i in bbox_pred]
    except:
        bbox_pred=0
    return jsonify([mAP_50, gt_labels, pred_labels, bbox_pred])

@app.route('/download', methods=['POST'])
def download():
    with open('annotations.json', 'r') as f:
        json_file= json.load(f)
    with open('Saved_annotations.json','w') as f:
        json.dump(json_file,f)
    data= request.get_json()
    plot_results(data)
    return 'ok'

@app.route('/restore_default', methods=['POST'])
def restore_default():
    if os.path.exists("images"):
        shutil.rmtree("images")

    os.makedirs("images")

    if os.path.exists("annotations.json"):
        os.remove("annotations.json")
    return 'ok'

if __name__ == "__main__":
    # app.run(port=5000)
    app.run(host="0.0.0.0", port=5000)
