from http.client import HTTPException
from fastapi import FastAPI, Request, Form, Query,File,UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import google.oauth2.id_token
from google.auth.transport import requests
from google.cloud import firestore
from typing import Optional
import json,os,shutil
from google.cloud import storage
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from PIL import Image
from io import BytesIO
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
    email = request.cookies.get("auth_email")
    print(email)
     
    users_ref = db.collection("User")
    query = users_ref.where('email', '==', email).limit(1)
    user_docs = query.stream()
    for doc in user_docs:
        user_doc = doc.to_dict()
        break
    print(user_doc)
    current_loggedIn=print(user_doc['UserName'])
    posts_list = []
    posts_ref = db.collection("Post")
    all_posts_docs = posts_ref.stream()

    for doc in all_posts_docs:
        post_doc = doc.to_dict()

        user_posts = post_doc.get('Posts', [])  # Notice capital "P" in 'Posts'

        for post in user_posts:
            post_entry = {
                'caption': post.get('caption', ''),
                'created_at': post.get('created_at'),
                'image_url': post.get('image_url', ''),
                'Username': post.get('username'),
            }
            posts_list.append(post_entry)
            print(posts_list)

    # Sort posts by created_at (latest first)
    posts_list.sort(key=lambda x: x['created_at'], reverse=True)

    # Limit to latest 50 posts
    posts_list = posts_list[:50]
     
    
    return templates.TemplateResponse("/home.html", {"request": request,"posts_list":posts_list})
    
 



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
    posts_list=[]
    for doc in query:
        posts_data=doc.to_dict()
        posts_list = posts_data.get('Posts', [])
        break
   # print(posts_data)
    posts_count=len(posts_list)
    
    sorted_posts = sorted(posts_list, 
                         key=lambda x: x.get('created_at', ''), 
                         reverse=True)
    
    
    return templates.TemplateResponse("/profile.html", {"request":request , 
                                                        "UserName": UserName,
                                                        "FirstName":FirstName ,
                                                        "posts_count":posts_count,
                                                        "followers_count":followers_count,
                                                        "following_count":following_count,
                                                        "posts": sorted_posts})
    



@app.get('/following.html', response_class=HTMLResponse)
async def searched_resuts(request: Request):
    print("follow button is clicked")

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
    if not matched_users:
       print("No matched users found.")


    return templates.TemplateResponse("/following.html", {"request": request, "matched_users": matched_users})

   
@app.post('/Follow', response_class=HTMLResponse)
async def follow(request: Request,
                  user_FirstName: Optional[str] = Form(None),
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

@app.get('/create_post.html', response_class=HTMLResponse)
async def create_post(request:Request):
    print("create post route enetr")
    
    
    
    return templates.TemplateResponse("/create_post.html",{"request":request})
 
 
 
   



DB_FILE = "posts.json"  # still your simulated db

# Function to upload to Firebase Storage
def upload_to_storage(file, filename):
    storage_client = storage.Client()
   # bucket = storage_client.bucket("focused-studio-451520-v1.appspot.com")
    bucket=storage_client.bucket("focused-studio-451520-v1.firebasestorage.app")
    # Specify the folder as "myfirstproject"
    blob = bucket.blob(f"My First Project/images/{filename}")
    blob.upload_from_file(file.file, content_type=file.content_type)
    blob.make_public()
    return blob.public_url




@app.post("/create_post", response_class=HTMLResponse)
async def create_post(request: Request,
                      caption: str = Form(...),
                      image: UploadFile = File(...)):
    print(" post request enter")

    try:
        email = request.cookies.get("auth_email")
        if not email:
            return JSONResponse({"error": "User not logged in"}, status_code=401)

        users_ref = db.collection("User")
        query = users_ref.where("email", "==", email).limit(1).stream()

        user_data = None
        for user in query:
            user_data = user.to_dict()
            username = user_data['UserName']
            break

        if not user_data:
            return JSONResponse({"error": "User not found in database"}, status_code=404)

        posts_ref = db.collection("Post")
        post_doc_ref = posts_ref.document(username)

        post_doc = post_doc_ref.get()
        existing_posts = post_doc.to_dict().get("Posts", []) if post_doc.exists else []

        # Check for duplicate by caption and filename
        for post in existing_posts:
            if post["caption"] == caption and image.filename in post["image_url"]:
                print(" Duplicate post detected — skipping insert")
                return templates.TemplateResponse("/home.html", {
                    "request": request,
                    "message": "Duplicate post ignored!",
                    "posts": list(reversed(existing_posts))
                })

        # Upload to Firebase Storage
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        filename = f"{timestamp}_{image.filename}"
        public_url = upload_to_storage(image, filename)

        post_entry = {
            "username": username,
            "caption": caption,
            "image_url": public_url,
            "created_at": datetime.utcnow().isoformat(),
            "comments": []
        }

        if post_doc.exists:
            post_doc_ref.update({
                "Posts": firestore.ArrayUnion([post_entry])
            })
        else:
            post_doc_ref.set({
                "Username": username,
                "Posts": [post_entry]
            })

        updated_post_doc = post_doc_ref.get()
        all_posts = updated_post_doc.to_dict().get("Posts", []) if updated_post_doc.exists else []

        return RedirectResponse(url="/home.html", status_code=303)

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)



@app.get("/profile/{UserName}", response_class=HTMLResponse)
async def profile_username( request:Request,
                           UserName:str):
    print("Entered profile")
    
    
    users_ref = db.collection("User")
    query = users_ref.where("UserName", "==", UserName).limit(1).stream()
    user_data = None
    for doc in query:
        user_data = doc.to_dict()
        break
    print(user_data)
   # UserName=user_data['UserName']
    FirstName=user_data['FirstName']
    followers_count=len(user_data['Followers'])
    following_count= len(user_data['Following'])
    
    
    post_ref= db.collection("Post")
    query=post_ref.where("Username","==",UserName).limit(1).stream()
    posts_list=[]
    for doc in query:
        posts_data=doc.to_dict()
        posts_list = posts_data.get('Posts', [])
        break
    
    posts_count=len(posts_list)
    
    sorted_posts = sorted(posts_list, 
                         key=lambda x: x.get('created_at', ''), 
                         reverse=True)
    
    
    return templates.TemplateResponse("/profile.html", {"request":request , 
                                                        "UserName": UserName,
                                                        "FirstName":FirstName ,
                                                        "posts_count":posts_count,
                                                        "followers_count":followers_count,
                                                        "following_count":following_count,
                                                        "posts": sorted_posts})
    

@app.get("/following/{UserName}", response_class=HTMLResponse)
async def respective_following(request:Request,
                               UserName:str):
    print(UserName)
    print("follow2 button is clicked")

   
    users_ref = db.collection("User")
    all_users = users_ref.stream()
    other_user = []
    following = []

    # Query the logged-in user's data to get their "Following" list
    logged_in_user = None
    query = users_ref.where("UserName", "==",UserName).limit(1).stream()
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

            if user_data['UserName'] != UserName:
                # Check if the logged-in user is following this user
                is_following = user_data['UserName'] in following_usernames
                other_user.append({
                    "FirstName": user_data['FirstName'],
                    "UserName": user_data['UserName'],
                    "is_following": is_following
                })
    
    return templates.TemplateResponse("/following.html", {"request": request, "users": other_user,"is_following": is_following})


@app.get("/followers/{UserName}", response_class=HTMLResponse)
async def followers(request:Request,
                    UserName:str):
    print(UserName)
    users_ref=db.collection("User")
    query = users_ref.where('UserName', '==', UserName).limit(1)
    results = query.stream()
    
    user_doc = None
    for doc in results:
        user_doc = doc.to_dict()
        break
    print(user_doc)
    followers_list = user_doc.get('Followers', [])
    print("the followers are below")
    print(followers_list)
    
    following_list=user_doc.get("Following",[])
    print("Following list")
    print(following_list)
    followers_usernames = [{'UserName':follower.get('UserName')} for follower in followers_list]
    following_usernames = [{'UserName':following.get('UserName')} for following in following_list]
    mutual_followers = [follower for follower in followers_usernames if follower in following_usernames]
    non_mutual_followers = [follower for follower in followers_usernames if follower not in mutual_followers]
    print(mutual_followers)
    print(non_mutual_followers)

    
    
    return templates.TemplateResponse("/followers.html",{"request":request,"followers_list":followers_list,"follower":mutual_followers, "non_mutual_followers": non_mutual_followers})





@app.get("/viewpost/{Username}/{caption}", response_class=HTMLResponse)
async def viewpost(request:Request,Username: str, caption: str):
    print(Username)
    print(caption)
    doc_ref = db.collection("Post").document(Username)
    doc = doc_ref.get()

    if not doc.exists:
        return HTMLResponse(content="User not found", status_code=404)

    data = doc.to_dict()
    posts = data.get("Posts", [])  # Make sure this matches your Firestore field name

    matched_post = None
    for post in posts:
        print("Checking caption:", post.get("caption"))
        if post.get("caption", "").strip() == caption.strip():
            matched_post = post
            break
    print(matched_post)
    
    comments = matched_post.get("comments", [])
    sorted_comments = sorted(comments, key=lambda x: x["timestamp"], reverse=True)

    # Limit to 5 comments, show the rest as hidden initially
    displayed_comments = sorted_comments[:5]
    remaining_comments = sorted_comments[5:]

    print(matched_post)
    return templates.TemplateResponse("/viewpost.html",{"request":request, "matched_post":matched_post, "comments": displayed_comments,"remaining_comments": remaining_comments})
    


@app.post("/add_comment")
async def add_comment(request: Request,
                      post_owner: str = Form(...),
                      post_created_at: str = Form(...),
                      comment: str = Form(...)):

    email = request.cookies.get("auth_email")
    print("Email from cookie:", email)
    if not email:
        return RedirectResponse("/login", status_code=302)
    
    #  Get the commenter (current user)
    user_query = db.collection("User").where("email", "==", email).limit(1).stream()
    commenter = None
    found_user = False
    for u in user_query:
        commenter = u.to_dict().get("UserName")  # Or use correct field name like "username"
        found_user = True
        break

    if not found_user:
        print("User not found in Firestore")
        return JSONResponse({"error": "User not found"}, status_code=404)

    if not commenter:
        return JSONResponse({"error": "Username not found for the user"}, status_code=404)

    # Locate the original post
    post_ref = db.collection("Post").document(post_owner)
    post_doc = post_ref.get()
    if not post_doc.exists:
        return JSONResponse({"error": "Post not found"}, status_code=404)

    post_data = post_doc.to_dict()
    posts = post_data.get("Posts", [])

    for post in posts:
        if post["created_at"] == post_created_at:
            post.setdefault("comments", []).append({
                "commenter": commenter,
                "text": comment,
                "timestamp": datetime.utcnow().isoformat()
            })
            break

    # Update post with new comment
    post_ref.update({"Posts": posts})

    return RedirectResponse(f"/viewpost/{post_owner}/{post['caption']}", status_code=303)
