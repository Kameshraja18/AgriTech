// Forum frontend script — uses main app API at /api/forum/posts
const apiBase = '/api/forum/posts';

function esc(s){ return String(s||'').replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }

document.addEventListener('DOMContentLoaded', ()=>{
  const form = document.getElementById('forumForm');
  form.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const title = (e.target.title && e.target.title.value) || (e.target.message && e.target.message.value) || 'Post';
    const content = (e.target.content && e.target.content.value) || (e.target.message && e.target.message.value) || '';
    const author = (e.target.author && e.target.author.value) || (e.target.name && e.target.name.value) || 'Anonymous';
    const payload = { title: title.slice(0,200), content: content.slice(0,5000), author };
    try{
      const r = await fetch(apiBase, {method:'POST',headers:{'Content-Type':'application/json'},body: JSON.stringify(payload)});
      if(r.status===201){ loadPosts(); form.reset(); showToast('Posted'); }
      else { const j=await r.json(); showToast(j.error || j.message || 'Post failed'); }
    }catch(e){ showToast('Network error'); }
  });
  loadPosts();
});

async function loadPosts(){
  try{
    const r = await fetch(apiBase);
    const posts = await r.json();
    const container = document.getElementById('forumPosts'); container.innerHTML='';
    if(!Array.isArray(posts) || posts.length===0){ container.innerHTML = '<div class="card small">No posts yet. Be the first to share!</div>'; return; }
    posts.slice().reverse().forEach(p=>{
      const el = document.createElement('article'); el.className='post card';
      const initials = (p.author||'A').split(' ').map(x=>x[0]).slice(0,2).join('').toUpperCase();
      const excerpt = (p.content||'').replace(/<[^>]+>/g,'').slice(0,320);
      const time = new Date(p.timestamp||p.created_at||Date.now()).toLocaleString();
      el.innerHTML = `
        <div class="avatar">${esc(initials)}</div>
        // Forum frontend script — uses main app API at /api/forum/posts
        const apiBase = '/api/forum/posts';

        function esc(s){ return String(s||'').replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }

        document.addEventListener('DOMContentLoaded', ()=>{
          // Wire post button (page uses inputs rather than a form)
          const postBtn = document.getElementById('postBtn');
          const clearBtn = document.getElementById('clearBtn');
          if(postBtn){ postBtn.addEventListener('click', createPost); }
          if(clearBtn){ clearBtn.addEventListener('click', ()=>{
            const title = document.getElementById('title'); const author = document.getElementById('author'); const content = document.getElementById('content');
            if(title) title.value=''; if(author) author.value=''; if(content) content.value='';
          }); }

          const doSearch = document.getElementById('doSearch');
          if(doSearch){ doSearch.addEventListener('click', ()=>{ loadPosts(true); }); }

          loadPosts();
        });

        async function createPost(){
          const titleEl = document.getElementById('title');
          const authorEl = document.getElementById('author');
          const contentEl = document.getElementById('content');
          const categoryEl = document.getElementById('category');
          const statusEl = document.getElementById('status');
          if(statusEl) statusEl.textContent = '';
          const title = titleEl ? titleEl.value.trim() : '';
          const content = contentEl ? contentEl.value.trim() : '';
          const author = authorEl ? authorEl.value.trim() : 'Anonymous';
          const category = categoryEl ? categoryEl.value : 'general';
          if(!title || !content){ if(statusEl) statusEl.textContent = 'Add title and content'; return; }
          const payload = { title: title.slice(0,200), content: content.slice(0,5000), author, category };
          try{
            const r = await fetch(apiBase, { method:'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
            const j = await r.json().catch(()=>null);
            if(r.status === 201){ showToast('Posted'); if(titleEl) titleEl.value=''; if(contentEl) contentEl.value=''; loadPosts(true); }
            else { showToast((j && (j.error||j.message)) || 'Post failed'); if(statusEl) statusEl.textContent = (j && (j.error||j.message)) || 'Post failed'; }
          }catch(e){ showToast('Network error'); if(statusEl) statusEl.textContent = 'Network error'; }
        }

        async function loadPosts(forceRefresh=false){
          try{
            const q = (document.getElementById('q') || {}).value || '';
            const sort = (document.getElementById('sort') || {}).value || 'new';
            const categoryFilter = (document.getElementById('categoryFilter') || {}).value || 'all';
            const r = await fetch(apiBase);
            const body = await r.json();
            const posts = Array.isArray(body) ? body : (body.posts || []);
            const container = document.getElementById('forumPosts'); if(!container) return;
            container.innerHTML = '';
            // Update stats
            const statCount = document.getElementById('statCount'); if(statCount) statCount.textContent = `${posts.length} posts`;

            if(!posts || posts.length === 0){ container.innerHTML = '<div class="card small">No posts yet. Be the first to share!</div>'; return; }

            // Optionally filter/search client-side
            let list = posts.slice();
            if(q){ const qq = q.toLowerCase(); list = list.filter(p => (p.title||'').toLowerCase().includes(qq) || (p.content||'').toLowerCase().includes(qq)); }
            if(categoryFilter && categoryFilter !== 'all'){ list = list.filter(p => (p.category||'').toLowerCase() === categoryFilter.toLowerCase()); }
            if(sort === 'new'){ list.sort((a,b)=> (b.created_at||'').localeCompare(a.created_at||'')); }
            if(sort === 'old'){ list.sort((a,b)=> (a.created_at||'').localeCompare(b.created_at||'')); }

            list.forEach(p=>{
              const el = document.createElement('article'); el.className = 'post card';
              const initials = (p.author||'A').split(' ').map(x=>x[0]).slice(0,2).join('').toUpperCase();
              const excerpt = (p.content||'').replace(/<[^>]+>/g,'').slice(0,320);
              const time = new Date(p.created_at||p.timestamp||Date.now()).toLocaleString();

              const avatar = document.createElement('div'); avatar.className = 'avatar'; avatar.textContent = esc(initials);
              const main = document.createElement('div'); main.className = 'post-main';
              const header = document.createElement('div'); header.style.display='flex'; header.style.alignItems='center'; header.style.gap='8px';
              const title = document.createElement('h3'); title.className='title'; title.textContent = p.title || '';
              const badge = document.createElement('span'); badge.className='badge'; badge.textContent = p.category || 'General';
              header.appendChild(title); header.appendChild(badge);
              const meta = document.createElement('div'); meta.className='meta'; meta.textContent = `by ${p.author || 'Anonymous'} • ${time}`;
              const pEx = document.createElement('p'); pEx.className='excerpt'; pEx.textContent = excerpt + ((p.content||'').length>320 ? '...' : '');
              const actions = document.createElement('div'); actions.style.marginTop = '8px';
              const btn = document.createElement('button'); btn.className='btn'; btn.textContent='View'; btn.addEventListener('click', ()=>openPost(p._id || p.id || ''));
              actions.appendChild(btn);
              main.appendChild(header); main.appendChild(meta); main.appendChild(pEx); main.appendChild(actions);
              el.appendChild(avatar); el.appendChild(main);
              container.appendChild(el);
            });
          }catch(e){ const container = document.getElementById('forumPosts'); if(container) container.innerHTML = '<div class="card">Failed to load posts</div>'; }
        }

        function openPost(id){ if(!id) return; fetch(apiBase + '?id=' + encodeURIComponent(id)).then(r=>r.json()).then(j=>{ const p=(j.posts&&j.posts[0])||j.post||j; if(p){ alert(`Title: ${p.title}\nAuthor: ${p.author || 'Anonymous'}\n\n${p.content}`); } }).catch(()=>showToast('Failed to load post'));
        }

        function showToast(msg){ const t=document.createElement('div'); t.className='toast'; t.textContent=msg; document.body.appendChild(t); setTimeout(()=>t.remove(),3000); }



