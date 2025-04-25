from http.client import HTTPException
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
        response.set_cookie(key="auth_email", value=(email))
        print(response)
        return response
        #return templates.TemplateResponse("/home.html", {"request": request, "response":response})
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
            "Followers":[],
            "Following":[],
            "first_login": True  
        }
        
        users_ref.add(users_data)
        print("users entered succesfully")
        return templates.TemplateResponse("/main.html",{"request":request})
    
    
@app.get('/profile.html', response_class=HTMLResponse)
async def profile(request:Request): 
    print("Entered profile")
    email = request.cookies.get("auth_email")
    print(email)
    users_ref=db.collection("User")
    users_ref = db.collection("User")
    query = users_ref.where("email", "==", email).limit(1).stream()
    user_data = None
    for doc in query:
        user_data = doc.to_dict()
        break
    print(user_data)
    UserName=user_data['UserName']
    FirstName=user_data['FirstName']
    followers_count=len(user_data['Followers'])
    following_count= len(user_data['Following'])
    
    
    post_ref= db.collection("Post")
    query=post_ref.where("Username","==",UserName).limit(1).stream()
  
    for doc in query:
        posts_data=doc.to_dict()
        break
    print(posts_data)
    posts_count=len(posts_data['Posts'])
    
    
    return templates.TemplateResponse("/profile.html", {"request":request , "UserName": UserName,"FirstName":FirstName ,"posts_count":posts_count,"followers_count":followers_count,"following_count":following_count})
    



@app.get('/following.html', response_class=HTMLResponse)
async def searched_resuts(request: Request):
    print("search button is clicked")

    logged_in_email = request.cookies.get("auth_email")
    print(logged_in_email)
    users_ref = db.collection("User")
    all_users = users_ref.stream()
    other_user = []
    following = []

    # Query the logged-in user's data to get their "Following" list
    logged_in_user = None
    query = users_ref.where("email", "==", logged_in_email).limit(1).stream()
    for user in query:
        logged_in_user = user.to_dict()
        break

    # If the logged-in user exists, check their "Following" list
    if logged_in_user:
        following_usernames = [user["UserName"] for user in logged_in_user['Following']]

        # Loop through all users and add a "Follow" or "Unfollow" button depending on the "Following" list
        for user in all_users:
            user_data = user.to_dict()
            print(user_data['email'])

            if user_data['email'] != logged_in_email:
                # Check if the logged-in user is following this user
                is_following = user_data['UserName'] in following_usernames
                other_user.append({
                    "FirstName": user_data['FirstName'],
                    "UserName": user_data['UserName'],
                    "is_following": is_following
                })
    
    return templates.TemplateResponse("/following.html", {"request": request, "users": other_user,"is_following": is_following})

@app.get('/search', response_class=HTMLResponse)
async def searched_results(request:Request,query:str=Query(...)):
    print("search route enter")
    users_ref = db.collection("User")
    matched_users = []
    
    logged_in_email=request.cookies.get("auth_email")
    print(logged_in_email)
    logged_in_user_query = users_ref.where("email", "==", logged_in_email).limit(1).stream()
    for user in logged_in_user_query:
        user_info=user.to_dict()
        following_usernames = [u["UserName"] for u in user_info.get("Following", [])]

    
    
    
    
    
    
    #for search 
    query_ref = users_ref.where("FirstName", ">=", query).where("FirstName", "<=", query + '\uf8ff').stream()

    for user in query_ref:
        user_data = user.to_dict()
        is_following = user_data["UserName"] in following_usernames
        matched_users.append({
            "FirstName": user_data["FirstName"],
            "UserName": user_data["UserName"],
            "is_following": is_following
        })
        print(matched_users)
        print(user_data['Following'])
    
    
    
    
    
    return templates.TemplateResponse("/following.html",{"request":request,"matched_users": matched_users,"is_following": is_following})
    
    
    
@app.post('/Follow', response_class=HTMLResponse)
async def follow(request: Request,
                  user_FirstName: str = Form(...),
                  user_UserName: str = Form(...)):
    print("Follow Button is clicked")
    logged_in_email = request.cookies.get("auth_email")
    print(logged_in_email)
    users_ref = db.collection("User")
    
    # Query to get the logged-in user and update their "Following" list
    query = users_ref.where("email", "==", logged_in_email).limit(1).stream()
    for user_docs in query:
        user_ref = users_ref.document(user_docs.id)  # get the document reference by ID
        logged_in_user_data = user_docs.to_dict()
        user_ref.update({
            "Following": firestore.ArrayUnion([{
                "FirstName": user_FirstName,
                "UserName": user_UserName
            }])
        })
        
    # to update in "Followers" list
    followed_user_query = users_ref.where("UserName", "==", user_UserName).limit(1).stream()
    for doc in followed_user_query:
        followed_user_ref = users_ref.document(doc.id)
        followed_user_ref.update({
            "Followers": firestore.ArrayUnion([{
                "FirstName": logged_in_user_data["FirstName"],
                "UserName": logged_in_user_data["UserName"]
            }])
        })
         # stop after the first match

    

        # After update, fetch the updated data for following users
    updated_doc = user_ref.get()
    updated_data = updated_doc.to_dict()
    following_data = updated_data.get("Following", [])
    following_UserNames = [user["UserName"] for user in following_data]
    print(following_UserNames)
    
    # After updating, fetch all users and check their follow status
    all_users = users_ref.stream()
    other_user = []
    for user in all_users:
        user_data = user.to_dict()
        if user_data['email'] != logged_in_email:
            is_following = user_data['UserName'] in following_UserNames
            other_user.append({
                "FirstName": user_data['FirstName'],
                "UserName": user_data['UserName'],
                "is_following": is_following
            })
    
    return templates.TemplateResponse("/following.html", {"request": request, "users": other_user, "following_UserNames": following_UserNames})
@app.post('/unfollow', response_class=HTMLResponse)
async def unfollow(request:Request,
                   user_FirstName:str=Form(...),
                   user_UserName:str=Form(...)):
    print("unfollow button is clicked ")
    print(user_FirstName)
    print(user_UserName)
    logged_in_email = request.cookies.get("auth_email")
    print(logged_in_email)
    users_ref = db.collection("User")
    query = users_ref.where("email", "==", logged_in_email).limit(1).stream()
    for user_docs in query:
        user_ref = users_ref.document(user_docs.id)  # get the document reference by ID
        logged_in_user_data = user_docs.to_dict()
        user_ref.update({
            "Following": firestore.ArrayRemove([{
                "FirstName": user_FirstName,
                "UserName": user_UserName
            }])
        })
        
    followed_user_query = users_ref.where("UserName", "==", user_UserName).limit(1).stream()
    for doc in followed_user_query:
        followed_user_ref = users_ref.document(doc.id)
        followed_user_ref.update({
            "Followers": firestore.ArrayRemove([{
                "FirstName": logged_in_user_data["FirstName"],
                "UserName": logged_in_user_data["UserName"]
            }])
        })
    updated_doc = user_ref.get()
    updated_data = updated_doc.to_dict()
    following_data = updated_data.get("Following", [])
    following_UserNames = [user["UserName"] for user in following_data]
    print(following_UserNames)
    all_users = users_ref.stream()
    other_user = []
    for user in all_users:
        user_data = user.to_dict()
        if user_data['email'] != logged_in_email:
            is_following = user_data['UserName'] in following_UserNames
            other_user.append({
                "FirstName": user_data['FirstName'],
                "UserName": user_data['UserName'],
                "is_following": is_following
            })
            
            
        
            
    return templates.TemplateResponse("/following.html", {"request": request, "users": other_user, "following_UserNames": following_UserNames})



   
    