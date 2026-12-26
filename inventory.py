import os, json, cv2, sys
import numpy as np
sys.path.append(r'/home/nvidia/work/codes')
from Computer_vision_assisting_package_raw.AI_Metrics import *
from rfdetr import RFDETRMedium
import torch.nn as nn
from torchvision import datasets, models
from torchvision.transforms import v2
import matplotlib.pyplot as plt
import tempfile, joblib

# global mode
global auto_annotate
global json_file_template
global img_name_list



global model_det
global model_clss
global temp_dir
global model_sp


auto_annotate=True
det_model_path= r'/home/nvidia/work/codes/malaria_ai_inference/models/v1_thin_RFDETR.pth'
det_model_path= r'/home/nvidia/work/codes/malaria_ai_inference/models/v0_thick_RFDETR.pth'

classification_model_path= r'/home/nvidia/work/codes/malaria_ai_training/output_classification/convnextL_wbc_v2_fine_tuned/best_model_params.pt'
device = "cuda" if torch.cuda.is_available() else "cpu"
transform=v2.Compose([v2.ToImage(), v2.ToDtype(torch.float32, scale=True)])
temp_dir= 'annotations_viz.json'

img_name_list=[]

def start_out(ai_mode):
    global json_file_template
    global auto_annotate
    global model_det
    global model_clss
    global model_sp

    ai_mode= str(ai_mode).lower() == 'true'

    if ai_mode==True:
        model_det= RFDETRMedium(pretrain_weights= det_model_path)
        model_clss= models.convnext_large(weights=None)
        num_ftrs= model_clss.classifier[-1].in_features
        model_clss.classifier[-1]= nn.Linear(num_ftrs,3,bias=True)
        model_clss = model_clss.to(device)
        model_clss.load_state_dict(torch.load(classification_model_path, weights_only=True))
        model_clss.eval()

        with open(r'/home/nvidia/work/codes/malaria_ai_training/model.pkl', 'rb') as f:
            model_sp= joblib.load(f)

    json_file_template={
    'images':[],
    'categories':[

    { 'id': 1, 'name': "Gametocyte (Pf)"},
    { 'id': 2, 'name': "Gametocyte (Pv)"},
    { 'id': 3, 'name': "RBC" },
    { 'id': 4, 'name': "Schizont (Pf)"},
    { 'id': 5, 'name': "Schizont (Pv)"},
    { 'id': 6, 'name': "WBC"},
    { 'id': 7, 'name': "pRBC (Pf)" },
    { 'id': 8, 'name': "pRBC (Pv)" },
    {'id':0, 'name':'cell'},
    {'id':-1, 'name':'corrections'},
    {'id':10, 'name':'pRBC'},
    {'id':9, 'name':'Platelet'},
    {'id':11, 'name':'Parasite'}],
    'annotations':[]}

    if not os.path.exists('annotations.json'):
        with open("annotations.json", "w") as f:
            json.dump(json_file_template, f)
        auto_annotate=True
    else:
        auto_annotate= False

def create_boxes_JSON(ai_mode, op_mode,data, IMAGE_FOLDER, label, action ='add'):
    with open('annotations.json','r') as f:
        json_file= json.load(f)
    img_names= data.keys()
    img_boxes= data.values()
    img_names= list(img_names)[0]
    img_boxes= list(img_boxes)[0]
    annot_id= max([a['id'] for a in json_file['annotations']], default=-1) + 1
    id= len(json_file['images'])

    for i in range(0, len(json_file['images'])):
        if json_file['images'][i]['file_name']==img_names:
            file_name= img_names
            id= i
            break
    if id==len(json_file['images']):
        file_name= img_names
        img= cv2.imread(os.path.join(IMAGE_FOLDER,file_name))
        h,w,_= img.shape
        json_file['images'].append({'id': id, 'file_name': file_name, 'width': w, 'height':h})

    img_path= os.path.join(IMAGE_FOLDER,file_name)
    gt_coords, _= provide_annotations('annotations.json', img_path)
    img= cv2.imread(img_path)

    for i in range(0, len(img_boxes)):
        x0, y0 = int(img_boxes[i]['x']), int(img_boxes[i]['y'])
        x1, y1 = int(img_boxes[i]['w'])+x0 , int(img_boxes[i]['h'])+ y0
        width, height= x1-x0, y1-y0

        if [x0,y0,width, height] in gt_coords:
            for j in range(0, len(json_file['annotations'])):
                if json_file['annotations'][j]['bbox']==[x0,y0,width, height] and json_file['annotations'][j]['image_id']==id:
                    if type(label)==int:
                        if label==-100:
                            print('Deleting')
                            json_file['annotations'].pop(j)
                            break
                        else:
                            json_file['annotations'][j]['category_id']= label
                            print('Before update', json_file['annotations'][j])
                            json_file['annotations'][j]['confidence_score']=1
                            print('After update', json_file['annotations'][j])

                    else:
                        print('Before update', json_file['annotations'][j])
                        json_file['annotations'][j]['bbox']= label
                        # json_file['annotations'][j]['category_id']= 3
                        json_file['annotations'][j]['confidence_score']=1
                        print('Before update', json_file['annotations'][j])

                    break
        elif action=='add':
            print('Adding new box')
            if op_mode=='Detection mode':
                category_id=0
            else:
                category_id=3
            json_file['annotations'].append({'id': annot_id, 'image_id':id, 'bbox':[x0,y0,width, height], 'area': width*height, 'category_id':category_id, 'confidence_score':1, 'addition':1})
            print('New box', json_file['annotations'][-1])

    with open("annotations.json", "w") as f:
        json.dump(json_file, f)
    gt_coords, gt_labels= provide_annotations('annotations.json', img_path)

    if ai_mode==False:
        gt_labels, pred_labels= len(gt_coords), 0
        return 0,gt_labels, pred_labels,0
    
    
    if op_mode=='Detection mode':
        try:
            metric, _,pred_coords= detection_metrics('annotations.json', img_path, model_det)
        except:
            metric, pred_coords=0,0
    if op_mode=='Classification mode':
        try:
            metric, pred_coords= classification_loop(gt_coords, img, gt_labels)
        except:
            metric, pred_coords=0,0

    try:
        conf_scores= [json_file['annotations'][i]['confidence_score'] for i in range(0, len(json_file['annotations'])) if json_file['annotations'][i]['image_id']==id]
    except:
        conf_scores= np.zeros(len(gt_coords))

    gt_labels, pred_labels= len(gt_coords), pred_coords
    return metric, gt_labels, pred_labels, conf_scores

def extract_boxes_JSON(ai_mode,op_mode,data, IMAGE_FOLDER):
    global temp_dir
    global img_name_list
    img_path= os.path.join(IMAGE_FOLDER, data)
    img= cv2.imread(img_path)
    img_name= os.path.basename(img_path)
    print('IMG NAME', img_name)

    if op_mode.endswith('visualization'):
        json_path= 'annotations_recorded.json'
        coords_img, labels_img=provide_annotations(json_path, img_path)

    else:
        json_path= 'annotations.json'
        coords_img, labels_img=provide_annotations('annotations.json', img_path)

    with open(json_path, 'r') as f:
                file= json.load(f)


    if ai_mode==False:
        coords, labels=provide_annotations(json_path, img_path)
        metric, pred_coords=0,0
        print(file, img_name)
        gt_labels, pred_labels= len(coords), pred_coords
        try:
            id = next(img['id'] for img in file['images'] if img['file_name'] == img_name)
            conf_scores= [file['annotations'][i]['confidence_score'] for i in range(0, len(file['annotations'])) if file['annotations'][i]['image_id']==id]
        except:
            conf_scores= np.zeros(len(coords))
            conf_scores=['undefined' for i in conf_scores]
        
        return coords, labels, metric, gt_labels, pred_labels, conf_scores
  

    if op_mode=='Detection mode' or op_mode=='Detection visualization':
        coords, labels=provide_annotations(json_path, img_path)
        try:
            metric, mAP_50_95, pred_coords= detection_metrics(json_path, img_path, model_det)
        except:
            metric, pred_coords=0,0
    if op_mode=='Classification mode' or op_mode=='Classification visualization':
        
        coords, labels=provide_annotations(json_path, img_path)
        try:
            metric, pred_coords= classification_loop(coords, img, labels)
        except:
            metric, pred_coords=0,0

    gt_labels, pred_labels= len(coords), pred_coords
    
    
    id = next(img['id'] for img in file['images'] if img['file_name'] == img_name)
    try:
        conf_scores= [file['annotations'][i]['confidence_score'] for i in range(0, len(file['annotations'])) if file['annotations'][i]['image_id']==id]
    except:
        conf_scores= np.zeros(len(coords))

    return coords_img, labels_img, metric, gt_labels, pred_labels, conf_scores

def set_up_annotations(ai_mode, op_mode,data, IMAGE_FOLDER):
    global json_file_template
    global auto_annotate
    global img_name_list
    pred_list=[]

    print('Setting up annotations')
    print('Auto Annotation mode', auto_annotate)
    print('AI Mode', ai_mode)
    print()

    if op_mode.endswith('visualization'):
        auto_annotate=True
        json_file= json_file_template
        dst= temp_dir


    else:
        with open('annotations.json', 'r') as f:
            json_file= json.load(f)
            dst= 'annotations.json'

    if ai_mode==False or auto_annotate==False:
        return 0,0

    img_name_list.append(data)
    img_path= os.path.join(IMAGE_FOLDER, data)
    img= cv2.imread(img_path)
    h,w,_= img.shape
    _, img_boxes, labels, _,conf_list=ai_analytics(None, img_path, model_det)


    id= len(json_file['images'])
    annot_id= max([a['id'] for a in json_file['annotations']], default=-1) + 1
    json_file['images'].append({'id': id, 'file_name': data, 'width': w, 'height':h})
    category_id=0
    cell_area=[]
    for i in range(0, len(img_boxes)):
        x0, y0 = int(img_boxes[i][0]), int(img_boxes[i][1])
        x1, y1 = int(img_boxes[i][2]), int(img_boxes[i][3])
        h,w= y1-y0, x1-x0
        cell_area.append((h*w)/1000)

    for i in range(0, len(img_boxes)):
        x0, y0 = int(img_boxes[i][0]), int(img_boxes[i][1])
        x1, y1 = int(img_boxes[i][2]), int(img_boxes[i][3])
        h,w= y1-y0, x1-x0

        if op_mode=='Classification mode':
            img_slice= img[y0:y1, x0:x1]
            pred, prob= classification_run(img_slice,cell_area=None,cell_mean=None, key='cell')
            pred_label= int(pred)
            if pred_label==1:
               pred= classification_run(img_slice,cell_area=cell_area[i], cell_mean=np.mean(cell_area),key='species')
               pred_label=int(pred)
            category_id = 3 if pred_label == 0 else 6 if pred_label == 2 else pred_label
            pred_list.append(round(prob,2))
        else:
            pred_list= conf_list
            category_id=11 if labels[i]=='Parasite' else 6 if labels[i]=='WBC' else 9 if labels[i]=='Platelets' else 0
        width, height= x1-x0, y1-y0
        json_file['annotations'].append({'id': annot_id+i, 'image_id':id, 'bbox':[x0,y0,width, height], 'area': width*height, 'category_id':category_id, 'confidence_score':round(float(pred_list[i]),2), 'addition':0})
    with open(dst, "w") as f:
        json.dump(json_file, f)

    return img_boxes, labels

def classification_run(img_slice, cell_area=None,cell_mean=None, key='cell'):
        if key=='cell':
            img_slice= cell_geometry(img_slice)
            img_slice= cv2.resize(img_slice, (224,224))
            img_slice= cv2.cvtColor(img_slice, cv2.COLOR_BGR2RGB)
            img_slice= transform(img_slice)[np.newaxis,:,:]

            pred, result= ai_analytics(None, img_slice, model_clss, name='CNN', mode='Classification')
            probs= torch.nn.functional.softmax(torch.from_numpy(result), dim=0).numpy()
            probs= np.max(probs)
            if pred==1:
                if probs<0.98:
                    pred=0
            if pred==2:
                if probs<0.95:
                    pred=0
            return int(pred), probs

        if key=='species':
            pred=int(model_sp.predict(np.array(cell_area/cell_mean).reshape(-1,1))[0])

            return pred


def classification_loop(coords,img, labels):
    pred, cell_area_arr, prbc_area=[],[],[]
    for i in range(0, len(coords)):
        x0, y0 = int(coords[i][0]), int(coords[i][1])
        x1, y1 = int(coords[i][2])+x0, int(coords[i][3])+y0
        img_slice= img[y0:y1, x0:x1]
        h,w,_= img_slice.shape

        cell_area= (h*w)/1000
        y_pred=classification_run(img_slice)[0]
        pred.append(y_pred)
        cell_area_arr.append(cell_area)
        if y_pred==1:
            prbc_area.append(cell_area)
        else:
            prbc_area.append(0)

    cell_area_arr= np.mean(cell_area_arr)

    prbc_area= [i/cell_area_arr for i in prbc_area]
    pred=[pred[i] if prbc_area[i]==0 else int(model_sp.predict(np.array(prbc_area[i]).reshape(-1,1))[0]) for i in range(0, len(pred))]

    print('raw gt', labels)
    print('raw pred', pred)
    print()

    # pred_coords = ['RBC' if i == 0 else 'WBC' if i == 2 else 'Parasite (pRBC)' for i in pred]

    pred_coords = ['RBC' if i == 0 else 'WBC' if i == 2 else 'pRBC (pV)' if i==8 else 'pRBC (pF)' for i in pred]
    print('pred coords', pred_coords)
    # labels = ['RBC' if i == 'RBC' else 'WBC' if i == 'WBC' else 'Parasite (pRBC)' for i in labels]
    labels = ['RBC' if i == 'RBC' else 'WBC' if i == 'WBC' else 'pRBC (pF)' if '(Pf)' in i else 'pRBC (pV)' for i in labels]
    print('gt labels', labels)

    metric= sum(a==b for a,b in zip(labels, pred_coords))
    pred_coords= len(pred_coords)
    metric= round((metric/len(labels)),3)
    return metric, pred_coords

def plot_results(data):
    x,y=[],[]
    plt.figure()
    y_mean=0
    for i in range(0, len(data)):
        x.append(list(data[i].keys())[0])
        y.append(list(data[i].values())[0])
        y_mean += y[i]    

    plt.plot(x,y)
    plt.xlabel('Image name')
    plt.ylabel('Accuracy')
    plt.text(0.98, 0.95, f'Net Accuracy: {y_mean/len(data):.2f}', transform=plt.gca().transAxes, ha='right', va='top', fontsize=12, fontweight='bold', bbox=dict(facecolor='white', edgecolor='black'))
    plt.xticks(rotation=45, ha='right')
    plt.savefig('Metrics.jpg')