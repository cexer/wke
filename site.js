const menu=document.getElementById("menu");
const panel=document.querySelector("aside");
function toggle(open) {
    panel.classList.toggle("open",open);
    menu.setAttribute("aria-expanded",String(open));
}
menu.onclick=()=>toggle(!panel.classList.contains("open"));
panel.addEventListener("click",e=>{ if(e.target.closest("a")) toggle(false); });
document.addEventListener("keydown",e=>{ if(e.key==="Escape") toggle(false); });
const language=document.querySelector("[hreflang]");
const localeLink=()=>{language.hash=location.hash;};
localeLink();
window.addEventListener("hashchange",localeLink);
for(const button of document.querySelectorAll(".tools button")) {
    button.onclick=async()=>{
        const block=button.parentElement.nextElementSibling;
        const label=button.textContent;
        try{
            await navigator.clipboard.writeText(block.textContent);
            button.textContent="✓";
            setTimeout(()=>button.textContent=label,1300);
        }catch(e){window.getSelection().selectAllChildren(block);}
    };
}
const search=document.getElementById("query");
if(search){
    const groups=document.querySelectorAll(".reference");
    function filter(){
        let count=0;
        const q=search.value.trim().toLowerCase();
        for(const group of groups){
            let matches=0;
            for(const item of group.querySelectorAll("article")){
                item.hidden=!item.querySelector("pre").textContent.toLowerCase().includes(q);
                if(!item.hidden) matches++;
            }
            group.hidden=matches===0;
            count+=matches;
        }
        document.getElementById("matches").textContent=String(count);
    }
    search.oninput=filter;
    function reveal(){
        const to=document.getElementById(location.hash.slice(1));
        if(to){search.value="";filter();to.scrollIntoView();}
    }
    window.addEventListener("hashchange",reveal);
    panel.addEventListener("click",e=>{if(e.target.closest('a[href^="#"]')){search.value="";filter();}});
    document.onkeydown=e=>{
        if(e.key==="/"&&document.activeElement!==search){e.preventDefault();search.focus();}
        if(e.key==="Escape"&&document.activeElement===search){search.value="";filter();search.blur();}
    };
    reveal();
}

document.querySelectorAll(".gallery").forEach(gallery=>{
    const buttons=gallery.querySelectorAll("button"), images=gallery.querySelectorAll("a");
    buttons.forEach((button,index)=>button.addEventListener("click",()=>{
        buttons.forEach((item,i)=>{
            item.setAttribute("aria-pressed",String(i===index));
            images[i].hidden=i!==index;
        });
    }));
});
