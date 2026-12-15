from django.contrib.auth.decorators import login_required
from django.http import HttpResponseNotAllowed, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import CommentForm, PostForm
from .models import Comment, Post

def post_list(request):
    posts=Post.objects.filter(published_date__lte=timezone.now()).order_by('-published_date')
    return render(request,'blog/post_list.html',{'posts':posts})

def post_detail(request,pk):
    post=get_object_or_404(Post,pk=pk)
    if not post.published_date and not request.user.is_authenticated:
        raise Http404('Post not found')
    comments=post.comments.all() if request.user.is_authenticated else post.approved_comments()
    return render(request,'blog/post_detail.html',{'post':post,'comments':comments})

@login_required
def post_new(request):
    form=PostForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        post=form.save(commit=False)
        post.author=request.user
        post.save()  # New entries stay drafts until explicitly published.
        return redirect('post_detail',pk=post.pk)
    return render(request,'blog/post_edit.html',{'form':form,'heading':'New post'})

@login_required
def post_edit(request,pk):
    post=get_object_or_404(Post,pk=pk)
    form=PostForm(request.POST or None,instance=post)
    if request.method=='POST' and form.is_valid():
        form.save()
        return redirect('post_detail',pk=post.pk)
    return render(request,'blog/post_edit.html',{'form':form,'heading':'Edit post'})

@login_required
def post_draft_list(request):
    posts=Post.objects.filter(published_date__isnull=True).order_by('created_date')
    return render(request,'blog/post_draft_list.html',{'posts':posts})

@login_required
def post_publish(request,pk):
    if request.method!='POST':return HttpResponseNotAllowed(['POST'])
    post=get_object_or_404(Post,pk=pk)
    post.publish()
    return redirect('post_detail',pk=post.pk)

@login_required
def post_remove(request,pk):
    if request.method!='POST':return HttpResponseNotAllowed(['POST'])
    post=get_object_or_404(Post,pk=pk)
    post.delete()
    return redirect('post_list')

def add_comment_to_post(request,pk):
    post=get_object_or_404(Post,pk=pk,published_date__lte=timezone.now())
    form=CommentForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        comment=form.save(commit=False)
        comment.post=post
        comment.save()  # Requires moderation before public display.
        return redirect('post_detail',pk=post.pk)
    return render(request,'blog/add_comment_to_post.html',{'form':form,'post':post})

@login_required
def comment_approve(request,pk):
    if request.method!='POST':return HttpResponseNotAllowed(['POST'])
    comment=get_object_or_404(Comment,pk=pk)
    comment.approve()
    return redirect('post_detail',pk=comment.post.pk)

@login_required
def comment_remove(request,pk):
    if request.method!='POST':return HttpResponseNotAllowed(['POST'])
    comment=get_object_or_404(Comment,pk=pk)
    post_pk=comment.post.pk
    comment.delete()
    return redirect('post_detail',pk=post_pk)
