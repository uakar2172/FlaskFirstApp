from flask import Flask,render_template,flash,redirect,url_for,session,logging,request
from flask_mysqldb import MySQL
from wtforms import Form,StringField,TextAreaField,PasswordField,validators
from passlib.hash import sha256_crypt
from functools import wraps




#Kullanici Giris Decorator'ı
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "logged_in" in session:
            return f(*args, **kwargs)
        else:
            flash("Bu sayfayi goruntulemek icin lutfen giris yapin...","danger")
            return redirect(url_for("login"))
    return decorated_function



#Kullanici Kayit Formu
class RegisterForm(Form):
    name=StringField("Ad Soyad",validators=[validators.Length(min=4,max=25)])
    username=StringField("Kullanici Adi",validators=[validators.Length(min=5,max=35)])
    email=StringField("Email Adresi",validators=[validators.Email(message="Gecersiz email adresi")])
    password=PasswordField("Parola",validators=[
        validators.DataRequired(message="Lütfen bir parola belirleyin."),
        validators.EqualTo(fieldname="confirm",message="Parolalar uyusmuyor")
                                                ])
    confirm=PasswordField("Parola Dogrula")

    
class LoginForm(Form):
    username=StringField("Kullanici Adi")
    password=PasswordField("Parola")




app = Flask(__name__)

app.secret_key="ybblog"

app.config["MYSQL_HOST"]="localhost"
app.config["MYSQL_USER"]="root"
app.config["MYSQL_PASSWORD"]=""
app.config["MYSQL_DB"]="ybblog"
app.config["MYSQL_CURSORCLASS"]="DictCursor"
mysql=MySQL(app)





@app.route("/")
def index():

    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


#Kayıt
@app.route("/register",methods=["GET","POST"])
def register():
    form=RegisterForm(request.form)
    if request.method=="POST" and form.validate():
        name=form.name.data
        username=form.username.data
        email=form.email.data
        password= sha256_crypt.encrypt(form.password.data)
        
        cursor=mysql.connection.cursor()
        sorgu="Insert into users(name,email,username,password) VALUES(%s,%s,%s,%s)"
        cursor.execute(sorgu,(name,email,username,password))
        mysql.connection.commit()
        cursor.close()
        flash("Basariyla kayit olundu","success")
        return redirect(url_for ("login"))
    else:

        return render_template("register.html",form=form)

#Giriş
@app.route("/login",methods=["GET","POST"])
def login():
    form=LoginForm(request.form)
    if request.method=="POST":
        username=form.username.data
        password_entered=form.password.data
        cursor=mysql.connection.cursor()
        sorgu="Select * From users where username=%s"

        result=cursor.execute(sorgu,(username,))
        if result > 0:
            data=cursor.fetchone()
            real_password=data["password"]
            if sha256_crypt.verify(password_entered,real_password):
                flash("Basariyla giris yaptiniz...","success")
                session["logged_in"] = True
                session["username"] = username
                return redirect(url_for("index"))
            else:
                flash("Parola dogru degil!","danger")
                return redirect(url_for("login"))
            
        else:
            flash("Boyle bir kullanici bulunamadi...","danger")
            return redirect(url_for("login"))


    
    return render_template("login.html",form=form)


#Cikis
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))



#Panel
@app.route("/dashboard")
@login_required
def dashboard():
    cursor=mysql.connection.cursor()
    sorgu="Select * From articles where author=%s"
    result=cursor.execute(sorgu,(session["username"],))
    if result >0:
        articles=cursor.fetchall()
        return render_template("dashboard.html",articles=articles)
    else:
        return render_template("dashboard.html")

#Detay Sayfasi
@app.route("/article/<string:id>")
def article(id):
    cursor=mysql.connection.cursor()
    sorgu="Select * From articles where id =%s"
    result=cursor.execute(sorgu,(id,))
    if result >0 :
        article=cursor.fetchone()
        return render_template("article.html",article=article)
    else:
        return render_template("article.html",article=None)


#Makale Arama







#Makale Guncelleme
@app.route("/edit/<string:id>",methods=["GET","POST"])
@login_required
def update(id):
    if request.method=="GET":
        cursor=mysql.connection.cursor()
        sorgu="Select * from articles where id =%s and author=%s"
        result=cursor.execute(sorgu,(id,session["username"]))
        if result==0:
            flash("Boyle bir makale yok veya bu isleme yetkiniz yok!","danger")
            return redirect(url_for("index"))
        else:
            article=cursor.fetchone()
            form=ArticleForm()
            form.title.data=article["title"]
            form.content.data=article["content"]
            return render_template("update.html",form=form)

    else:
        form=ArticleForm(request.form)
        newTitle=form.title.data
        newContent=form.content.data
        sorgu2="Update articles Set title=%s,content=%s where id = %s"
        cursor=mysql.connection.cursor()
        cursor.execute(sorgu2,(newTitle,newContent,id))
        mysql.connection.commit()
        flash("Makale basariyla guncellendi","success")
        return redirect(url_for("dashboard"))



#Makale Silme
@app.route("/delete/<string:id>")
@login_required
def delete(id):
    cursor=mysql.connection.cursor()
    sorgu="Select * From articles where author = %s and id = %s"
    result=cursor.execute(sorgu,(session["username"],id))

    if result > 0:
        sorgu2="Delete from articles where id =%s"
        cursor.execute(sorgu2,(id,))
        mysql.connection.commit()
        flash("Makale basariyla silindi...","success")

        return redirect(url_for("dashboard"))

    else:
        flash("Boyle bir makale yok veya bu isleme yetkiniz yok!","danger")
        return redirect(url_for("index"))



#Makale Sayfasi
@app.route("/articles")
def articles():
    cursor=mysql.connection.cursor()
    sorgu="Select * From articles"
    result=cursor.execute(sorgu)
    if result > 0 :
        articles=cursor.fetchall()
        return render_template("articles.html",articles=articles)
    
    
    else:
        flash("Makale bulunmamaktadir.","danger")
        return render_template("articles.html")

#Makale Ekleme
@app.route("/addarticle",methods=["GET","POST"])
def addarticle():
    form=ArticleForm(request.form)
    if request.method=="POST" and form.validate():
        title=form.title.data
        content=form.content.data
        cursor=mysql.connection.cursor()
        sorgu="Insert into articles(title,author,content) VALUES(%s,%s,%s)"
        cursor.execute(sorgu,(title,session["username"],content))
        mysql.connection.commit()

        cursor.close()

        flash("Makale Basariyla Eklendi...","success")
        return redirect(url_for("dashboard"))
    
    return render_template("addarticle.html",form=form)

#Makale Form
class ArticleForm(Form):
    title= StringField("Makale Basligi",validators=[validators.length(min=5,max=100)])
    content=TextAreaField("Makale İcerigi",validators=[validators.length(min=10)])

#Arama Url
@app.route("/search",methods=["GET","POST"])
def search():
    if request.method=="GET":
        return redirect(url_for("index"))
    else:
        keyword=request.form.get("keyword")
        cursor = mysql.connection.cursor()
        sorgu = "SELECT * FROM articles WHERE title LIKE %s"
        result = cursor.execute(sorgu, ("%" + keyword + "%",))
        if result == 0:
            flash("Aranan kelimeye uygun makale bulunamadi...","warning")
            return redirect(url_for("articles"))
        else:
            articles=cursor.fetchall()
            return render_template("articles.html",articles=articles)





if __name__ == "__main__":
    app.run(debug=True)