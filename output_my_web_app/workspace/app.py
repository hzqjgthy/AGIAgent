from flask import Flask, render_template, request, flash, redirect, url_for

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# 主页路由
@app.route('/')
def home():
    '''主页'''
    return render_template('home.html')

# 关于页面路由
@app.route('/about')
def about():
    '''关于页面'''
    return render_template('about.html')

# 联系表单路由
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    '''联系表单页面'''
    if request.method == 'POST':
        # 获取表单数据
        name = request.form.get('name', '')
        email = request.form.get('email', '')
        message = request.form.get('message', '')
        
        # 简单验证
        if not name or not email or not message:
            flash('请填写所有必填字段！', 'error')
        else:
            # 在实际应用中，这里可以保存到数据库或发送邮件
            flash(f'谢谢 {name}！我们已收到您的消息，会尽快回复您。', 'success')
            return redirect(url_for('contact'))
    
    return render_template('contact.html')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)