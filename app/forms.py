from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SelectField, SubmitField, BooleanField, FileField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional
from flask_wtf.file import FileAllowed

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    submit = SubmitField('登录')


class RegisterForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=2, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    school = StringField('学校', validators=[DataRequired()])
    major = StringField('专业')
    avatar = FileField('头像（可选）', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], '只能上传图片文件')
    ])
    submit = SubmitField('注册')


class ProfileForm(FlaskForm):
    school = StringField('学校', validators=[DataRequired()])
    major = StringField('专业')
    bio = TextAreaField('个人简介')
    avatar = FileField('头像', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], '只能上传图片文件')
    ])
    submit = SubmitField('保存')


class PostForm(FlaskForm):
    title = StringField('标题', validators=[DataRequired(), Length(max=200)])
    content = TextAreaField('内容', validators=[DataRequired()])
    board_id = SelectField('板块', coerce=int, validators=[DataRequired()])
    submit = SubmitField('发布')


class CommentForm(FlaskForm):
    content = TextAreaField('评论', validators=[DataRequired()])
    submit = SubmitField('提交评论')


class BoardForm(FlaskForm):
    name = StringField('板块名称', validators=[DataRequired(), Length(max=50)])
    description = StringField('板块描述', validators=[Length(max=200)])
    submit = SubmitField('创建')


class ReviewForm(FlaskForm):
    action = SelectField('操作', choices=[
        ('approve', '通过'),
        ('reject', '拒绝')
    ])
    reason = TextAreaField('拒绝原因（拒绝时填写）', validators=[Optional()])
    submit = SubmitField('提交')
