from fastapi import FastAPI, Request, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import google.oauth2.id_token
from google.auth.transport import requests
from google.cloud import firestore
from typing import Optional
import json
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime



app=FastAPI()


db = firestore.Client()
app.mount("/static", StaticFiles(directory='static'), name='static')
templates = Jinja2Templates(directory="templates")
firebase_request_adapter = requests.Request()

@app.get("/", response_class=HTMLResponse)
async def root(request:Request):
    print("main route enter ")
    id_token= request.cookies.get("token")
   
    user_token=None
    
    if id_token:
        try:
            user_token=google.oauth2.id_token.verify_firebase_token(id_token,firebase_request_adapter)
        except ValueError as err:
            print(str(err))
    return templates.TemplateResponse('main.html', {'request': request, 'user_token':user_token})



# from here users 

@app.post("/" , response_class=HTMLResponse)
async def login(request:Request, email: str = Form(...), password: str = Form(...), action: Optional[str] = Form(None)):
    print("post enter")
    users_ref = db.collection("User")
    
    
    query = users_ref.where("email", "==", email).stream()
    existing_user = list(query)
    
    
    if existing_user:
        user_data = existing_user[0].to_dict() 
      
        if 'first_login' not in user_data or user_data['first_login'] is True:
            posts_ref = db.collection("Post")
            posts_ref.add({
                "Username": user_data['UserName'],  
                "Date": firestore.SERVER_TIMESTAMP,  
                "Posts": []  
            })
            
            users_ref.document(existing_user[0].id).update({"first_login": False})
            
        response = RedirectResponse(url="/home.html", status_code=303)
        response.set_cookie(key="auth_email", value=email)
        return templates.TemplateResponse("/home.html", {"request": request})
    else:
       
        return templates.TemplateResponse("main.html",{"request": request,"error_message":"user not found please try register "})
    
@app.get("/home.html", response_class=HTMLResponse)
async def serve_home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})
    
 



@app.get('/signup.html', response_class=HTMLResponse) 
async def signup(request:Request):
    print("get eneter")
    id_token= request.cookies.get("token")
    error_message =" "
    user_token=None
    
    if id_token:
        try:
            user_token=google.oauth2.id_token.verify_firebase_token(id_token,firebase_request_adapter)
        except ValueError as err:
            print(str(err))
    
    
    
    return templates.TemplateResponse("/signup.html",{"request":request})
@app.post('/signup', response_class=HTMLResponse) 
async def signup(request:Request,
                FirstName: str = Form(...),
                LastName: str = Form(...),
                email: str = Form(...),
                UserName:str=Form(...),
                password: str = Form(...)):
    error_message=" "
    print("signup button is clicked ")  
    #print(FirstName) 
    users_ref=db.collection("User")
    query=users_ref.where("email","==", email).stream()
    existing_user=list(query)
    if existing_user:
        print("user already exist")
        return templates.TemplateResponse("/signup.html",{"request":request, "error_message":"user with mail already exit"})
    else:
        users_data = {
            "FirstName": FirstName,
            "LastName": LastName,
            "email": email,
            "password": password,
            "UserName":UserName,
            "first_login": True  
        }
        
        users_ref.add(users_data)
        print("users entered succesfully")
        return templates.TemplateResponse("/main.html",{"request":request})
    
    
@app.get('/profile.html', response_class=HTMLResponse)
async def profile(request:Request): 
    print("enetr to profile")
    
    users_ref= db.collection("User") 
     
       
       
       
       
    return templates.TemplateResponse("/profile.html",{"request":request})