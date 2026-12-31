var Qt=globalThis,Zt=Qt.ShadowRoot&&(Qt.ShadyCSS===void 0||Qt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,sn=Symbol(),Di=new WeakMap,Et=class{constructor(e,r,n){if(this._$cssResult$=!0,n!==sn)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=r}get styleSheet(){let e=this.o,r=this.t;if(Zt&&e===void 0){let n=r!==void 0&&r.length===1;n&&(e=Di.get(r)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),n&&Di.set(r,e))}return e}toString(){return this.cssText}},Fi=t=>new Et(typeof t=="string"?t:t+"",void 0,sn),R=(t,...e)=>{let r=t.length===1?t[0]:e.reduce((n,s,a)=>n+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(s)+t[a+1],t[0]);return new Et(r,t,sn)},Hi=(t,e)=>{if(Zt)t.adoptedStyleSheets=e.map(r=>r instanceof CSSStyleSheet?r:r.styleSheet);else for(let r of e){let n=document.createElement("style"),s=Qt.litNonce;s!==void 0&&n.setAttribute("nonce",s),n.textContent=r.cssText,t.appendChild(n)}},an=Zt?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let r="";for(let n of e.cssRules)r+=n.cssText;return Fi(r)})(t):t;var{is:Cl,defineProperty:Ml,getOwnPropertyDescriptor:Ll,getOwnPropertyNames:Ol,getOwnPropertySymbols:Nl,getPrototypeOf:Il}=Object,Jt=globalThis,Ui=Jt.trustedTypes,Dl=Ui?Ui.emptyScript:"",Fl=Jt.reactiveElementPolyfillSupport,At=(t,e)=>t,on={toAttribute(t,e){switch(e){case Boolean:t=t?Dl:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let r=t;switch(e){case Boolean:r=t!==null;break;case Number:r=t===null?null:Number(t);break;case Object:case Array:try{r=JSON.parse(t)}catch{r=null}}return r}},zi=(t,e)=>!Cl(t,e),Bi={attribute:!0,type:String,converter:on,reflect:!1,useDefault:!1,hasChanged:zi};Symbol.metadata??=Symbol("metadata"),Jt.litPropertyMetadata??=new WeakMap;var Ee=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,r=Bi){if(r.state&&(r.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((r=Object.create(r)).wrapped=!0),this.elementProperties.set(e,r),!r.noAccessor){let n=Symbol(),s=this.getPropertyDescriptor(e,n,r);s!==void 0&&Ml(this.prototype,e,s)}}static getPropertyDescriptor(e,r,n){let{get:s,set:a}=Ll(this.prototype,e)??{get(){return this[r]},set(o){this[r]=o}};return{get:s,set(o){let d=s?.call(this);a?.call(this,o),this.requestUpdate(e,d,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??Bi}static _$Ei(){if(this.hasOwnProperty(At("elementProperties")))return;let e=Il(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(At("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(At("properties"))){let r=this.properties,n=[...Ol(r),...Nl(r)];for(let s of n)this.createProperty(s,r[s])}let e=this[Symbol.metadata];if(e!==null){let r=litPropertyMetadata.get(e);if(r!==void 0)for(let[n,s]of r)this.elementProperties.set(n,s)}this._$Eh=new Map;for(let[r,n]of this.elementProperties){let s=this._$Eu(r,n);s!==void 0&&this._$Eh.set(s,r)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let r=[];if(Array.isArray(e)){let n=new Set(e.flat(1/0).reverse());for(let s of n)r.unshift(an(s))}else e!==void 0&&r.push(an(e));return r}static _$Eu(e,r){let n=r.attribute;return n===!1?void 0:typeof n=="string"?n:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,r=this.constructor.elementProperties;for(let n of r.keys())this.hasOwnProperty(n)&&(e.set(n,this[n]),delete this[n]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Hi(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,r,n){this._$AK(e,n)}_$ET(e,r){let n=this.constructor.elementProperties.get(e),s=this.constructor._$Eu(e,n);if(s!==void 0&&n.reflect===!0){let a=(n.converter?.toAttribute!==void 0?n.converter:on).toAttribute(r,n.type);this._$Em=e,a==null?this.removeAttribute(s):this.setAttribute(s,a),this._$Em=null}}_$AK(e,r){let n=this.constructor,s=n._$Eh.get(e);if(s!==void 0&&this._$Em!==s){let a=n.getPropertyOptions(s),o=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:on;this._$Em=s;let d=o.fromAttribute(r,a.type);this[s]=d??this._$Ej?.get(s)??d,this._$Em=null}}requestUpdate(e,r,n,s=!1,a){if(e!==void 0){let o=this.constructor;if(s===!1&&(a=this[e]),n??=o.getPropertyOptions(e),!((n.hasChanged??zi)(a,r)||n.useDefault&&n.reflect&&a===this._$Ej?.get(e)&&!this.hasAttribute(o._$Eu(e,n))))return;this.C(e,r,n)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,r,{useDefault:n,reflect:s,wrapped:a},o){n&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,o??r??this[e]),a!==!0||o!==void 0)||(this._$AL.has(e)||(this.hasUpdated||n||(r=void 0),this._$AL.set(e,r)),s===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(r){Promise.reject(r)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[s,a]of this._$Ep)this[s]=a;this._$Ep=void 0}let n=this.constructor.elementProperties;if(n.size>0)for(let[s,a]of n){let{wrapped:o}=a,d=this[s];o!==!0||this._$AL.has(s)||d===void 0||this.C(s,void 0,a,d)}}let e=!1,r=this._$AL;try{e=this.shouldUpdate(r),e?(this.willUpdate(r),this._$EO?.forEach(n=>n.hostUpdate?.()),this.update(r)):this._$EM()}catch(n){throw e=!1,this._$EM(),n}e&&this._$AE(r)}willUpdate(e){}_$AE(e){this._$EO?.forEach(r=>r.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(r=>this._$ET(r,this[r])),this._$EM()}updated(e){}firstUpdated(e){}};Ee.elementStyles=[],Ee.shadowRootOptions={mode:"open"},Ee[At("elementProperties")]=new Map,Ee[At("finalized")]=new Map,Fl?.({ReactiveElement:Ee}),(Jt.reactiveElementVersions??=[]).push("2.1.2");var dn=globalThis,Wi=t=>t,Xt=dn.trustedTypes,ji=Xt?Xt.createPolicy("lit-html",{createHTML:t=>t}):void 0,cn="$lit$",Ae=`lit$${Math.random().toFixed(9).slice(2)}$`,un="?"+Ae,Hl=`<${un}>`,nt=document,Mt=()=>nt.createComment(""),Lt=t=>t===null||typeof t!="object"&&typeof t!="function",pn=Array.isArray,Qi=t=>pn(t)||typeof t?.[Symbol.iterator]=="function",ln=`[ 	
\f\r]`,Ct=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,qi=/-->/g,Ki=/>/g,tt=RegExp(`>|${ln}(?:([^\\s"'>=/]+)(${ln}*=${ln}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Gi=/'/g,Vi=/"/g,Zi=/^(?:script|style|textarea|title)$/i,hn=t=>(e,...r)=>({_$litType$:t,strings:e,values:r}),l=hn(1),mp=hn(2),fp=hn(3),W=Symbol.for("lit-noChange"),c=Symbol.for("lit-nothing"),Yi=new WeakMap,rt=nt.createTreeWalker(nt,129);function Ji(t,e){if(!pn(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return ji!==void 0?ji.createHTML(e):e}var Xi=(t,e)=>{let r=t.length-1,n=[],s,a=e===2?"<svg>":e===3?"<math>":"",o=Ct;for(let d=0;d<r;d++){let u=t[d],h,f,m=-1,g=0;for(;g<u.length&&(o.lastIndex=g,f=o.exec(u),f!==null);)g=o.lastIndex,o===Ct?f[1]==="!--"?o=qi:f[1]!==void 0?o=Ki:f[2]!==void 0?(Zi.test(f[2])&&(s=RegExp("</"+f[2],"g")),o=tt):f[3]!==void 0&&(o=tt):o===tt?f[0]===">"?(o=s??Ct,m=-1):f[1]===void 0?m=-2:(m=o.lastIndex-f[2].length,h=f[1],o=f[3]===void 0?tt:f[3]==='"'?Vi:Gi):o===Vi||o===Gi?o=tt:o===qi||o===Ki?o=Ct:(o=tt,s=void 0);let y=o===tt&&t[d+1].startsWith("/>")?" ":"";a+=o===Ct?u+Hl:m>=0?(n.push(h),u.slice(0,m)+cn+u.slice(m)+Ae+y):u+Ae+(m===-2?d:y)}return[Ji(t,a+(t[r]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),n]},Ot=class t{constructor({strings:e,_$litType$:r},n){let s;this.parts=[];let a=0,o=0,d=e.length-1,u=this.parts,[h,f]=Xi(e,r);if(this.el=t.createElement(h,n),rt.currentNode=this.el.content,r===2||r===3){let m=this.el.content.firstChild;m.replaceWith(...m.childNodes)}for(;(s=rt.nextNode())!==null&&u.length<d;){if(s.nodeType===1){if(s.hasAttributes())for(let m of s.getAttributeNames())if(m.endsWith(cn)){let g=f[o++],y=s.getAttribute(m).split(Ae),w=/([.?@])?(.*)/.exec(g);u.push({type:1,index:a,name:w[2],strings:y,ctor:w[1]==="."?tr:w[1]==="?"?rr:w[1]==="@"?nr:st}),s.removeAttribute(m)}else m.startsWith(Ae)&&(u.push({type:6,index:a}),s.removeAttribute(m));if(Zi.test(s.tagName)){let m=s.textContent.split(Ae),g=m.length-1;if(g>0){s.textContent=Xt?Xt.emptyScript:"";for(let y=0;y<g;y++)s.append(m[y],Mt()),rt.nextNode(),u.push({type:2,index:++a});s.append(m[g],Mt())}}}else if(s.nodeType===8)if(s.data===un)u.push({type:2,index:a});else{let m=-1;for(;(m=s.data.indexOf(Ae,m+1))!==-1;)u.push({type:7,index:a}),m+=Ae.length-1}a++}}static createElement(e,r){let n=nt.createElement("template");return n.innerHTML=e,n}};function it(t,e,r=t,n){if(e===W)return e;let s=n!==void 0?r._$Co?.[n]:r._$Cl,a=Lt(e)?void 0:e._$litDirective$;return s?.constructor!==a&&(s?._$AO?.(!1),a===void 0?s=void 0:(s=new a(t),s._$AT(t,r,n)),n!==void 0?(r._$Co??=[])[n]=s:r._$Cl=s),s!==void 0&&(e=it(t,s._$AS(t,e.values),s,n)),e}var er=class{constructor(e,r){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=r}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:r},parts:n}=this._$AD,s=(e?.creationScope??nt).importNode(r,!0);rt.currentNode=s;let a=rt.nextNode(),o=0,d=0,u=n[0];for(;u!==void 0;){if(o===u.index){let h;u.type===2?h=new ut(a,a.nextSibling,this,e):u.type===1?h=new u.ctor(a,u.name,u.strings,this,e):u.type===6&&(h=new ir(a,this,e)),this._$AV.push(h),u=n[++d]}o!==u?.index&&(a=rt.nextNode(),o++)}return rt.currentNode=nt,s}p(e){let r=0;for(let n of this._$AV)n!==void 0&&(n.strings!==void 0?(n._$AI(e,n,r),r+=n.strings.length-2):n._$AI(e[r])),r++}},ut=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,r,n,s){this.type=2,this._$AH=c,this._$AN=void 0,this._$AA=e,this._$AB=r,this._$AM=n,this.options=s,this._$Cv=s?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,r=this._$AM;return r!==void 0&&e?.nodeType===11&&(e=r.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,r=this){e=it(this,e,r),Lt(e)?e===c||e==null||e===""?(this._$AH!==c&&this._$AR(),this._$AH=c):e!==this._$AH&&e!==W&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Qi(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==c&&Lt(this._$AH)?this._$AA.nextSibling.data=e:this.T(nt.createTextNode(e)),this._$AH=e}$(e){let{values:r,_$litType$:n}=e,s=typeof n=="number"?this._$AC(e):(n.el===void 0&&(n.el=Ot.createElement(Ji(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===s)this._$AH.p(r);else{let a=new er(s,this),o=a.u(this.options);a.p(r),this.T(o),this._$AH=a}}_$AC(e){let r=Yi.get(e.strings);return r===void 0&&Yi.set(e.strings,r=new Ot(e)),r}k(e){pn(this._$AH)||(this._$AH=[],this._$AR());let r=this._$AH,n,s=0;for(let a of e)s===r.length?r.push(n=new t(this.O(Mt()),this.O(Mt()),this,this.options)):n=r[s],n._$AI(a),s++;s<r.length&&(this._$AR(n&&n._$AB.nextSibling,s),r.length=s)}_$AR(e=this._$AA.nextSibling,r){for(this._$AP?.(!1,!0,r);e!==this._$AB;){let n=Wi(e).nextSibling;Wi(e).remove(),e=n}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},st=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,r,n,s,a){this.type=1,this._$AH=c,this._$AN=void 0,this.element=e,this.name=r,this._$AM=s,this.options=a,n.length>2||n[0]!==""||n[1]!==""?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=c}_$AI(e,r=this,n,s){let a=this.strings,o=!1;if(a===void 0)e=it(this,e,r,0),o=!Lt(e)||e!==this._$AH&&e!==W,o&&(this._$AH=e);else{let d=e,u,h;for(e=a[0],u=0;u<a.length-1;u++)h=it(this,d[n+u],r,u),h===W&&(h=this._$AH[u]),o||=!Lt(h)||h!==this._$AH[u],h===c?e=c:e!==c&&(e+=(h??"")+a[u+1]),this._$AH[u]=h}o&&!s&&this.j(e)}j(e){e===c?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},tr=class extends st{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===c?void 0:e}},rr=class extends st{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==c)}},nr=class extends st{constructor(e,r,n,s,a){super(e,r,n,s,a),this.type=5}_$AI(e,r=this){if((e=it(this,e,r,0)??c)===W)return;let n=this._$AH,s=e===c&&n!==c||e.capture!==n.capture||e.once!==n.once||e.passive!==n.passive,a=e!==c&&(n===c||s);s&&this.element.removeEventListener(this.name,this,n),a&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},ir=class{constructor(e,r,n){this.element=e,this.type=6,this._$AN=void 0,this._$AM=r,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(e){it(this,e)}},es={M:cn,P:Ae,A:un,C:1,L:Xi,R:er,D:Qi,V:it,I:ut,H:st,N:rr,U:nr,B:tr,F:ir},Ul=dn.litHtmlPolyfillSupport;Ul?.(Ot,ut),(dn.litHtmlVersions??=[]).push("3.3.3");var ts=(t,e,r)=>{let n=r?.renderBefore??e,s=n._$litPart$;if(s===void 0){let a=r?.renderBefore??null;n._$litPart$=s=new ut(e.insertBefore(Mt(),a),a,void 0,r??{})}return s._$AI(t),s};var mn=globalThis,xe=class extends Ee{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let r=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=ts(r,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return W}};xe._$litElement$=!0,xe.finalized=!0,mn.litElementHydrateSupport?.({LitElement:xe});var Bl=mn.litElementPolyfillSupport;Bl?.({LitElement:xe});(mn.litElementVersions??=[]).push("4.2.2");var ae={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},Fe=t=>(...e)=>({_$litDirective$:t,values:e}),$e=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,r,n){this._$Ct=e,this._$AM=r,this._$Ci=n}_$AS(e,r){return this.update(e,r)}update(e,r){return this.render(...r)}};var{I:zl}=es,rs=t=>t;var is=t=>t.strings===void 0,ns=()=>document.createComment(""),pt=(t,e,r)=>{let n=t._$AA.parentNode,s=e===void 0?t._$AB:e._$AA;if(r===void 0){let a=n.insertBefore(ns(),s),o=n.insertBefore(ns(),s);r=new zl(a,o,t,t.options)}else{let a=r._$AB.nextSibling,o=r._$AM,d=o!==t;if(d){let u;r._$AQ?.(t),r._$AM=t,r._$AP!==void 0&&(u=t._$AU)!==o._$AU&&r._$AP(u)}if(a!==s||d){let u=r._$AA;for(;u!==a;){let h=rs(u).nextSibling;rs(n).insertBefore(u,s),u=h}}}return r},He=(t,e,r=t)=>(t._$AI(e,r),t),Wl={},sr=(t,e=Wl)=>t._$AH=e,ss=t=>t._$AH,ar=t=>{t._$AR(),t._$AA.remove()};var as=(t,e,r)=>{let n=new Map;for(let s=e;s<=r;s++)n.set(t[s],s);return n},H=Fe(class extends $e{constructor(t){if(super(t),t.type!==ae.CHILD)throw Error("repeat() can only be used in text expressions")}dt(t,e,r){let n;r===void 0?r=e:e!==void 0&&(n=e);let s=[],a=[],o=0;for(let d of t)s[o]=n?n(d,o):o,a[o]=r(d,o),o++;return{values:a,keys:s}}render(t,e,r){return this.dt(t,e,r).values}update(t,[e,r,n]){let s=ss(t),{values:a,keys:o}=this.dt(e,r,n);if(!Array.isArray(s))return this.ut=o,a;let d=this.ut??=[],u=[],h,f,m=0,g=s.length-1,y=0,w=a.length-1;for(;m<=g&&y<=w;)if(s[m]===null)m++;else if(s[g]===null)g--;else if(d[m]===o[y])u[y]=He(s[m],a[y]),m++,y++;else if(d[g]===o[w])u[w]=He(s[g],a[w]),g--,w--;else if(d[m]===o[w])u[w]=He(s[m],a[w]),pt(t,u[w+1],s[m]),m++,w--;else if(d[g]===o[y])u[y]=He(s[g],a[y]),pt(t,s[m],s[g]),g--,y++;else if(h===void 0&&(h=as(o,y,w),f=as(d,m,g)),h.has(d[m]))if(h.has(d[g])){let _=f.get(o[y]),b=_!==void 0?s[_]:null;if(b===null){let C=pt(t,s[m]);He(C,a[y]),u[y]=C}else u[y]=He(b,a[y]),pt(t,s[m],b),s[_]=null;y++}else ar(s[g]),g--;else ar(s[m]),m++;for(;y<=w;){let _=pt(t,u[w+1]);He(_,a[y]),u[y++]=_}for(;m<=g;){let _=s[m++];_!==null&&ar(_)}return this.ut=o,sr(t,u),W}});var os="important",jl=" !"+os,oe=Fe(class extends $e{constructor(t){if(super(t),t.type!==ae.ATTRIBUTE||t.name!=="style"||t.strings?.length>2)throw Error("The `styleMap` directive must be used in the `style` attribute and must be the only part in the attribute.")}render(t){return Object.keys(t).reduce((e,r)=>{let n=t[r];return n==null?e:e+`${r=r.includes("-")?r:r.replace(/(?:^(webkit|moz|ms|o)|)(?=[A-Z])/g,"-$&").toLowerCase()}:${n};`},"")}update(t,[e]){let{style:r}=t.element;if(this.ft===void 0)return this.ft=new Set(Object.keys(e)),this.render(e);for(let n of this.ft)e[n]==null&&(this.ft.delete(n),n.includes("-")?r.removeProperty(n):r[n]=null);for(let n in e){let s=e[n];if(s!=null){this.ft.add(n);let a=typeof s=="string"&&s.endsWith(jl);n.includes("-")||a?r.setProperty(n,a?s.slice(0,-11):s,a?os:""):r[n]=s}}return W}});var j=Fe(class extends $e{constructor(t){if(super(t),t.type!==ae.PROPERTY&&t.type!==ae.ATTRIBUTE&&t.type!==ae.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!is(t))throw Error("`live` bindings can only contain a single expression")}render(t){return t}update(t,[e]){if(e===W||e===c)return e;let r=t.element,n=t.name;if(t.type===ae.PROPERTY){if(e===r[n])return W}else if(t.type===ae.BOOLEAN_ATTRIBUTE){if(!!e===r.hasAttribute(n))return W}else if(t.type===ae.ATTRIBUTE&&r.getAttribute(n)===e+"")return W;return sr(t),e}});var fn="parcels";function Se(t,e,r){return t.callService(fn,e,r,void 0,!1)}async function gn(t,e,r){let s=(await t.callService(fn,e,r,void 0,!1,!0))?.response;return typeof s=="object"&&s!==null?s:null}async function ls(t,e,r){let n=(await gn(t,e,r))?.parcel_id;return typeof n=="string"&&n!==""?n:null}function L(t,e,r={}){return t.callWS({...r,type:`${fn}/${e}`})}var Ce={amazon:"Amazon Logistics",asendia:"Asendia",bpost:"bpost",brt:"BRT",cainiao:"Cainiao",chronopost:"Chronopost",colissimo:"Colissimo",correos:"Correos",correos_express:"Correos Express",ctt:"CTT",ctt_expresso:"CTT Expresso",deutsche_post:"Deutsche Post",dhl:"DHL",dpd:"DPD",evri:"Evri",fedex:"FedEx",gls:"GLS",hermes:"Hermes",inpost:"InPost",la_poste:"La Poste",mondial_relay:"Mondial Relay",mrw:"MRW",nacex:"Nacex",paack:"Paack",postnl:"PostNL",poste_italiane:"Poste Italiane",royal_mail:"Royal Mail",sda:"SDA",seur:"SEUR",tnt:"TNT",ups:"UPS",usps:"USPS",vinted_go:"Vinted Go",yunexpress:"YunExpress",other:"Other"},ds={ctt_expresso:"ctt",correos_express:"correos",deutsche_post:"dhl",seur:"dpd",evri:"hermes",colissimo:"la_poste",tnt:"fedex",vinted_go:"inpost"};function _n(t){return!t||t==="other"?null:Object.hasOwn(ds,t)?ds[t]??t:t}function or(){return Object.entries(Ce).filter(([t])=>t!=="other").map(([t,e])=>({id:t,name:e})).sort((t,e)=>t.name.localeCompare(e.name,"en",{sensitivity:"base"})).concat([{id:"other",name:Ce.other??"Other"}])}function cs(t){return Object.hasOwn(Ce,t)?Ce[t]??t:t}var i={weekCardName:"Parcels week",weekCardDescription:"A Monday to Sunday calendar of your parcel deliveries.",listCardName:"Parcels without a date",listCardDescription:"Active parcels that don't have a delivery date yet.",todayCardName:"Parcels today",todayCardDescription:"Today's deliveries and pickups, and the next delivery. Hides while there's nothing.",reviewCardName:"Parcels review",reviewCardDescription:"E-mails and possible duplicates that need a decision. Shown to administrators, and to others while one of their private parcels may be a duplicate.",defaultWeekTitle:"Parcels",defaultListTitle:"No date yet",defaultReviewTitle:"Parcels review",defaultTodayTitle:"Today",todayNothing:"Nothing today",todayNext:"Next",todayNextMore:"+{count} that day",todayHiddenNote:"Hidden on the dashboard while there's nothing today and nothing next.",tomorrow:"Tomorrow",loading:"Loading parcels\u2026",loadError:"Couldn't load parcels: {message}",refreshError:"Couldn't update parcels: {message}",unknownError:"Unknown error",close:"Close",cancel:"Cancel",save:"Save",dismissMessage:"Dismiss message",configInvalid:"Invalid configuration: expected a map of options.",configTitle:'Invalid configuration: "title" must be text.',configShowArchived:'Invalid configuration: "show_archived" must be true or false.',configPerson:'Invalid configuration: "person" must be a person, such as person.alex.',configHideWhenEmpty:'Invalid configuration: "hide_when_empty" must be true or false.',configAppearance:'Invalid configuration: "appearance" must be card or plain.',previousWeek:"Previous week",nextWeek:"Next week",today:"Today",goToToday:"Go to the current week",weekNavigation:"Week navigation",weekOf:"Week of {range}",refresh:"Check mailboxes now",refreshFailed:"Couldn't check the mailboxes: {message}",addParcel:"Add parcel",searchParcels:"Search parcels",searchTitle:"Search parcels",searchLabel:"Shop, carrier, item, tracking or order number",searchHint:"Every parcel Parcels keeps, archived ones included until Parcels forgets them. Someone else's private parcels show only as private.",searchResults:"Parcels found",searchNone:"No parcels found",searchOne:"1 parcel found",searchMany:"{count} parcels found",searchMore:"Showing the first {count}: type more to narrow them.",searchNotMine:"Not for this home",exportParcels:"Export parcels",exportTitle:"Export parcels",exportIntro:"A file with a row for each parcel you can see here, archived ones included until Parcels forgets them: its shop, carrier, numbers, status, days and items. Never a PIN, a pickup code or a link. Someone else's private parcels aren't in it.",exportFormat:"Format",exportCsv:"CSV, for spreadsheets",exportJson:"JSON, with the exact values",exportSeparator:"Separator",exportComma:"Comma (,)",exportSemicolon:"Semicolon (;)",exportSeparatorHint:"Excel in a language that writes decimals with a comma, as Portuguese or German, expects a semicolon.",exportArchived:"Include archived parcels",exportPreparing:"Preparing the file\u2026",exportReadyOne:"1 parcel",exportReady:"{count} parcels",exportDownload:"Download",exportShare:"Share",exportCopy:"Copy",exportShowText:"Show as text",exportTextLabel:"The file's text: select it and copy it",exportDownloaded:"Downloading {filename}.",exportShared:"Shared.",exportCopied:"Copied. Paste it in a spreadsheet or a text file.",exportCopyFailed:"Couldn't copy it: download it instead.",exportShareFailed:"Couldn't share it: download it instead.",exportFailed:"Couldn't make the file.",statistics:"Delivery statistics",statsTitle:"Delivery statistics",statsPeriod:"Months",statsLast3:"Last 3 months",statsLast12:"Last 12 months",statsGroup:"By",statsCarriers:"Carriers",statsShops:"Shops",statsLoading:"Loading the statistics\u2026",statsFailed:"Couldn't load the statistics.",statsSummary:"{count} parcels delivered, {from} to {to}.",statsSummaryOne:"1 parcel delivered, {from} to {to}.",statsPrivate:"{count} private parcels not counted.",statsPrivateOne:"1 private parcel not counted.",statsNone:"No deliveries in these months.",statsScrollHint:"Scroll sideways to see every column.",statsCarrier:"Carrier",statsShop:"Shop",statsDelivered:"Delivered",statsTypical:"Typical",statsSlowest:"Slowest",statsOnTime:"On time",statsEarly:"Early",statsLate:"Late",statsMissed:"Missed",statsPickups:"Picked up",statsAll:"All",statsUnknownCarrier:"Unknown carrier",statsUnknownShop:"Unknown shop",statsDay:"1 day",statsDays:"{count} days",statsDaysMore:"over 30 days",statsApprox:"about {value}",statsOnTimeOf:"{count} of {total}",statsPercent:"{percent}%",statsSortBy:"Sort by {column}",statsNoteOnTime:"On time: delivered by the end of the first day or window that the shop or the carrier promised and Parcels saw, early ones included; the shop may have promised another before. A percentage shows from 20 parcels with a promise.",statsNoteDays:"Typical and slowest: working days from shipped to delivered, without the day it shipped; a delivery on a later day counts at least one, even on a Saturday. The slowest, which 9 in 10 deliveries took or less, shows from 30 parcels and is approximate.",statsNoteCount:"Missed: parcels whose delivery was missed at least once. Picked up: collected at a point or locker. Deliveries Parcels inferred count, but not for days or on time; parcels marked Not mine don't. The totals stay after Parcels forgets the parcels.",testEmail:"Test this e-mail",testEmailLabel:"Test this e-mail: {row}",testEmailTitle:"Test this e-mail",testEmailIntro:"How Parcels reads this e-mail now, and what it would do with it. Nothing changes: no parcel, list, notification or statistic.",testEmailLoading:"Reading the e-mail\u2026",testEmailFailed:"Couldn't read the e-mail.",testFromMailbox:"Downloaded again from its mailbox.",testFromFile:"From the file {name}.",testFromAFile:"From a file.",testCheckedAs:"Its sender is checked with the authentication results that {provider}'s server wrote at its top, as they are in the file: nothing proves a file's headers.",testNotChecked:"It has no authentication results from Gmail's or Outlook.com's server on top, so its sender can't be verified.",testGmail:"Gmail",testOutlook:"Outlook.com",testFrom:"From",testSubject:"Subject",testReceived:"Received",testReadingTitle:"How Parcels reads it",testReader:"Reader",testReaderNone:"None: nothing recognised it",testReaderAi:"The local AI",testKind:"Kind",testConfidence:"Confidence",testShop:"Shop",testOrders:"Order numbers",testItems:"Items",testShipment:"Shipment {number}",testNoShipment:"No shipment.",testCarrier:"Carrier",testNumber:"Tracking number",testNone:"None",testStatus:"Says",testExpected:"Expected",testWindow:"Time window",testPickupPoint:"Pickup point",testCode:"Code",testCodeFound:"Found, not shown",testCollectBy:"Collect by",testNextAttempt:"Next attempt",testWhyTitle:"Why",testSenderVerified:"{domain}: verified ({method}) and a sender Parcels knows or you trust.",testSenderUnknown:"{domain}: authenticated ({method}), but not a sender Parcels knows or you trust.",testSenderUnverified:"{domain}: not verified. {reason}.",testSenderShopify:"Sent through Shopify.",testNotes:"Notes",testWouldTitle:"What Parcels would do now",testWouldOwn:"A parcel of its own.",testWouldJoin:"Joins {parcels}.",testWouldJoinMany:"Joins {parcels}, as one parcel.",testWouldHidden:"a parcel you can't see",testWouldNothing:"Nothing to add to a parcel.",testWouldReview:"Needs review: {reason}.",testWouldAi:"Waits for the local AI to read it: {reason}.",testWouldFiltered:"Filtered: not about a parcel, from a sender Parcels doesn't know.",testWouldIgnored:"Ignored: you ignore this sender.",testWouldUnverified:"Ignored: not about a parcel, and its sender isn't verified.",testWouldNotParcel:"Nothing: it isn't about a parcel.",testWouldRefund:"Nothing: it's about a refund, not a parcel.",testWouldReturn:"A return pickup, listed with returns.",testWouldUnknown:"Something this page doesn't know: {action}.",testAiTitle:"The local AI",testAiRead:"Read with the local AI",testAiHint:"Asks the local AI how it reads this e-mail, as it would for an e-mail Parcels isn't sure about. It may take a minute or more; nothing it reads is kept.",testAiReading:"Waiting for the local AI\u2026",testAiTime:"Answered in {seconds} s.",testAiTimeOne:"Answered in 1 s.",testAiNotConfigured:"No local AI is set up in the Parcels options.",testAiTimeout:"The local AI took too long.",testAiUnavailable:"The local AI wasn't available.",testAiRefused:"The AI task isn't a local one, so Parcels doesn't use it.",testAiBadOutput:"The local AI's answer wasn't usable.",testAiFailed:"The local AI didn't answer.",testAiRejected:"Its answer didn't pass Parcels' checks, so nothing in it would be used.",testSampleTitle:"Sample with personal data replaced",testSampleMake:"Make a sample",testSampleHint:"A copy of this e-mail to share in a bug report, with names, addresses, phone numbers, e-mail addresses, numbers, codes, items, pickup points and the personal parts of links replaced, and images and attachments removed. Made in memory; nothing is kept.",testSampleMaking:"Making the sample\u2026",testSampleWarning:"Review it before you share it: it's a made-up test e-mail that still needs your eyes, not an anonymous one. Dates, the shop and what was bought can still identify an order, and the leak check only proves that the values Parcels knew are gone.",testSampleSame:"The sample reads the same as the e-mail, and none of the values Parcels found in it is left.",testSampleRefused:"Couldn't make a safe sample of this e-mail.",testSampleParts:"How it was sent, part by part:",testSamplePartBytes:"{type}, {bytes} bytes",testSamplePartByte:"{type}, 1 byte",testSamplePartFile:"a file",testReadText:"The text Parcels read",testReadTextHint:"What Parcels' readers get of this e-mail, with codes and the secrets of links hidden. Shown to administrators only; nothing is kept.",testReadTextEmpty:"Parcels read no text in this e-mail.",testSampleOriginal:"This e-mail",testSampleCopy:"The sample",testSampleReplaced:"Replaced",testSampleCount:"{kind}: {count}",testSampleFormats:"{before} \u2192 {after}",testSampleDownload:"Download .eml",testSampleShare:"Share",testSampleDownloaded:"Downloading {filename}.",testSampleShared:"Shared.",testSampleShareFailed:"Couldn't share it: download it instead.",recipientLabel:"For",recipientAutomatic:"{name} \xB7 named in its e-mail",recipientConfirmed:"{name} \xB7 you said so",recipientNotFor:"Not for {name}",recipientQuestion:"For {name}?",recipientQuestionHint:"Its e-mail names who it's for, and it may be {name}. Nothing changes until you say Yes; a No is remembered for this parcel.",recipientYes:"Yes",recipientNo:"No",recipientYesLabel:"Yes, it's for {name}",recipientNoLabel:"No, it isn't for {name}",testRecipient:"Who it's for",timelineTranslated:"Translated",timelineOriginal:"Original",timelineShowOriginal:"Show original",timelineShowTranslation:"Show translation",testFile:"Test an .eml file",testFileHint:"An e-mail saved from your mailbox as an .eml file, up to 1 MB: Parcels reads it in memory, as Test this e-mail does, and keeps nothing.",testFileTooLarge:"That file is larger than 1 MB.",testFileUnreadable:"Couldn't open that file.",calendarFeed:"Deliveries in your phone's calendar",feedTitle:"Deliveries in your calendar",feedIntro:"Your phone's calendar can show the deliveries you see here: Apple Calendar, Google Calendar and Outlook subscribe to a private link, which Parcels keeps up to date.",feedWhat:"Each delivery shows its shop, carrier, status, time window and pickup point, never its tracking number or PIN. Someone else's private parcels aren't in it.",feedItemsOn:'Item names are included, as "Show item names on the lock screen and in calendars" is on in the Parcels options.',feedItemsOff:"Item names aren't included.",feedPrivacy:"Anyone with the link can see these deliveries without signing in, so keep it to yourself. You can make a new link or stop sharing here at any time.",feedLoading:"Loading your link\u2026",feedCreate:"Make a link",feedLink:"Your calendar link",feedCopy:"Copy link",feedCopied:"Copied. Paste it in your calendar app.",feedCopyFailed:"Couldn't copy automatically. The link is selected, so you can copy it yourself.",feedHowTitle:"Adding it to a calendar",feedHowApple:"iPhone and iPad: in Settings, Apps \u203A Calendar \u203A Calendar Accounts \u203A Add Account \u203A Other \u203A Add Subscribed Calendar, then paste the link. Mac: in Calendar, File \u203A New Calendar Subscription.",feedHowGoogle:"Google Calendar: on a computer, in Google Calendar, Other calendars \u203A + \u203A From URL, then paste the link. Google can take hours to show changes.",feedHowOutlook:"Outlook: Add calendar \u203A Subscribe from web, then paste the link.",feedReach:"Calendar apps fetch the link from Home Assistant, so your phone must reach this address. Google and Outlook fetch it from their servers, so for them it must be reachable from the internet.",feedNoUrl:"Home Assistant doesn't know its own address, so this is the one this browser uses. Set Home Assistant's URLs in Settings \u203A System \u203A Network.",feedReset:"New link",feedResetAsk:"Make a new link? The current one stops working: calendars that use it stop updating until you give them the new one.",feedResetDone:"New link made. The old one no longer works.",feedDelete:"Stop sharing",feedDeleteAsk:"Stop sharing? The link stops working, and calendars that use it stop updating. Remove the calendar from them too.",feedDeleteDone:"Sharing stopped. The link no longer works.",noDeliveriesThisWeek:"No deliveries this week",noDeliveriesThisDay:"No deliveries",filterLabel:"Show parcels",filterAll:"All",filterActive:"Active",filterRecent:"Recent",filterRecentHint:"Changed or expected this week",filterCompleted:"Completed",filterAttention:"Needs attention",filterAttentionHint:"Late, past their delivery window, without news for days, or delayed",filterEmptyWeek:"Nothing to show this week with this filter",filterNote:"Filter: {filter}",filterShowAll:"Show all",todayTag:"Today",lateGroup:"Late",lateExpected:"Late \xB7 expected {date}",lateSince:"Late \xB7 since {date}",lateExpectedLabel:"Late, expected {date}",lateSinceLabel:"Late since {date}",attentionOne:"1 needs attention",attentionMany:"{count} need attention",attentionLabel:"Show the parcels that need attention",attentionLaterOne:"1 more in a later week",attentionLater:"{count} more in later weeks",attentionLaterLabel:"Go to the first later week with a parcel that needs attention",windowMissed:"Window missed",windowMissedAt:"Window missed \xB7 {window}",windowMissedLabel:"Delivery window missed",windowMissedAtLabel:"Delivery window {window} missed",stuckOne:"No news for 1 working day",stuckDays:"No news for {count} working days",stuckNoDays:"No news for a while",delayed:"Delayed",noticeWindowMissed:"It was expected today, {window}, and isn't delivered yet.",noticeLate:"It was expected on {date} and isn't delivered yet.",noticeLateSince:"A delivery was missed or there was a problem on {date}, and it isn't delivered yet.",noticeStuck:"{stuck}: the last came {when}. The carrier's tracking may know more.",noticeStuckNoWhen:"{stuck}. The carrier's tracking may know more.",noticeDelayed:"The carrier said it's delayed ({when}).",noticeDelayedNoWhen:"The carrier said it's delayed.",estimated:"Estimated {date}",estimatedOn:"estimated {date}",estimateShopCarrier:"{count} earlier deliveries by {carrier} from this shop",estimateCarrier:"{count} earlier deliveries by {carrier}",estimateShop:"{count} earlier deliveries from this shop",estimateThisCarrier:"this carrier",estimateSameDay:"the same day",estimateOneDay:"1 working day",estimateDays:"{count} working days",estimateDayRange:"{low}\u2013{high} working days",estimateAfterShipping:"after shipping",estimateAfterOrder:"after the order",estimateReason:"From {deliveries}, which mostly took {days} {after}.",attentionReviewOne:"1 to review",attentionReview:"{count} to review",attentionReviewLabel:"Go to Needs review",reviewCardMissing:"Add the Parcels review card to this page to see what needs review.",privateParcel:"Private parcel",unnamedParcel:"Parcel",packages:"{count} packages",carrierNotKnown:"Carrier not known yet",carrierNotKnownLabel:"carrier not known yet",carrierIs:"carrier {carrier}",hasCode:"PIN in the details",pin:"PIN {code}",unknownSeller:"Unknown seller",itemsCount:"{count} items",itemsNotKnown:"Items not known yet",possibly:"Possibly: {items}",possiblyOr:" or ",holdVerb:"May hold {orders}",heldVerb:"May have held {orders}",holdOrdersOne:"1 order",holdOrdersMany:"{count} orders",holdMore:"{count} more",holdState:"{line}, {state}",holdOut:"out for delivery",holdOutSome:"{count} out for delivery",holdUnconfirmed:"not confirmed",holdUnconfirmedSome:"{count} not confirmed",holdShort:"{line} \xB7 {state}",holdShortOut:"{count} out",holdRestSpoken:"and {count} more",itemsMore:"{name} +{count}",possibleMatches:"Possibly the same package as",possibleHintOrderMany:"Not confirmed: the carrier's e-mails for these deliveries don't name an order. Merge the one this package came in, or rule out the others.",possibleHintOrderOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge it if this package came in it, or rule it out.",possibleHintDeliveryMany:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order that came in it, or rule out the others.",possibleHintDeliveryOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order if it came in it, or rule it out.",possibleHintStemMany:"Not confirmed: this parcel's e-mails name only a shipment that several packages share. Merge the package they're about, or rule out the others.",possibleHintStemOne:"Not confirmed: this parcel's e-mails name only a shipment reference. Merge the package if they're about it, or rule it out.",possibleHintShipment:"Not confirmed: an e-mail names only the shipment this package is part of. Merge it if it's about this package, or rule it out.",possibleHintAmazonMany:"Not confirmed: Amazon's tracking fits these deliveries equally well. Merge the one this package came in, or rule out the others.",possibleHintAmazonOne:"Not confirmed: Amazon's tracking fits this delivery's times. Merge it if this package came in it, or rule it out.",possibleHintAmazonDeliveryMany:"Not confirmed: Amazon's tracking of these orders fits this delivery's times. Merge the ones that came in it, and rule out the rest.",possibleHintAmazonDeliveryOne:"Not confirmed: Amazon's tracking of this order fits this delivery's times. Merge the order if it came in it, or rule it out.",possibleHintSameOrderMany:"Not confirmed: these name the same order, which may come in more than one package. Merge the one about this package, or rule out the others.",possibleHintSameOrderOne:"Not confirmed: both name the same order, which may come in more than one package. Merge it if it's about the same package, or rule it out.",possibleHintShopMany:"Not confirmed: the carrier's e-mails for these packages name the shop, not the order. Merge the one this order came in, or rule out the others.",possibleHintShopOne:"Not confirmed: the carrier's e-mails for this package name the shop, not the order. Merge it if this order came in it, or rule it out.",possibleHintShopPackageMany:"Not confirmed: the carrier's e-mails for this package name the shop, not the order. Merge the order that came in it, or rule out the others.",possibleHintShopPackageOne:"Not confirmed: the carrier's e-mails for this package name the shop, not the order. Merge the order if it came in it, or rule it out.",possibleHintBoxMore:"An order was merged into this box. Merge any other order that came in it, then select Done.",possibleHintBoxMoreOrder:"Another order was merged into this box. Merge this one too if it came in it, or rule it out.",boxMoreTitle:"Merge another order into this box?",mergeMakesPrivate:"Merging makes it private: only its owners will see it.",orderNewsHint:"Select Edit and add the tracking number of the package that came. Once one of the order's packages is delivered, this leaves Needs review by itself.",boxMoreHint:"Merge each other order that came in this box. Select Done when the others didn't.",boxDoneLabel:"Done: no other order came in {title}",candidateEmail:"1 e-mail from {name}",candidateEmails:"{count} e-mails from {name}",candidateUpdate:"1 update from {name}",candidateUpdates:"{count} updates from {name}",candidateMore:"+{count} more",carrierEmailsNoItems:"Carrier e-mails don't list items",trackingNoItems:"Tracking updates don't list items",couldAlsoBe:"Could also be: {list}",couldAlsoBeOrder:"{items} (order {tail})",notThisOne:"Not this one",notThisOneLabel:"Not this one: {candidate} isn't {title}",notInBoxLabel:"Not this one: {order} isn't in {box}",mergeIntoBoxLabel:"Merge {order} into {box}",aiBadge:"AI",aiBadgeLabel:"found by the local AI",aiFilledLabel:"details filled in by the local AI",privateLabel:"private",autoMerged:"Auto-merged \u2014 check",autoMergedLabel:"merged automatically, please check",undo:"Undo",undoMergeLabel:"Undo the automatic merge of {title}",undoAllMergeLabel:"Undo all: take apart the automatic merge of {box}",undoAll:"Undo all",mergePartsLabel:"Merged into this parcel",undoPartLabel:"Undo: take {part} out of {box}",mergePartUnknown:"Another parcel",mergePartUndoneNotice:"Taken out: {part}.",handMergedOne:"You merged another parcel into this one.",handMergedMany:"You merged {count} parcels into this one.",undoHandMergeLabel:"Undo: take the parcel you merged out of {box}",undoHandMergeManyLabel:"Undo: take {count} parcels out of {box}",undoAllHandMergeLabel:"Undo all: take {count} parcels out of {box}",undoFailed:"Couldn't undo the merge: {message}",keep:"Keep",keepMergeLabel:"Keep the automatic merge of {title}",keepFailed:"Couldn't keep the merge: {message}",inferred:"Delivery inferred \u2014 check",inferredLabel:"delivery inferred, please check",undoInferredLabel:"Undo the inferred delivery of {title}",undoInferredFailed:"Couldn't undo the delivery: {message}",keepInferredLabel:"Keep the inferred delivery of {title}",keepInferredFailed:"Couldn't keep the delivery: {message}",handDeliveredNotice:"Marked delivered by hand. Undo if it hasn't arrived.",undoHandDeliveredLabel:"Undo marking {title} delivered",shopDeliveredNotice:"{shop} said the order was delivered; the carrier hasn't. Undo if it hasn't arrived.",undoShopDeliveredLabel:"Undo the delivery {shop} reported for {title}",notMineNotice:"Archived as not for this home, with a notification's Not mine button. Undo brings it back.",undoNotMineLabel:"Undo archiving {title} as not mine",notMineLine:"Not for this home:",notMineOpenLabel:"{title}, not for this home",notMineOpenTitle:"Open its details, where Undo brings it back",awaitingNumber:"No tracking number from the shop",awaitingNumberLabel:"no tracking number from the shop",awaitingNumberNotice:"No tracking number from the shop. Find it on the shop's order page, then add it here.",awaitingNumberNoLinkNotice:"No tracking number from the shop. Find it in your account on the shop's website, then add it here.",openOrderPage:"Open order page",openOrderPageLabel:"Open the order page of {title}",addTrackingNumber:"Add tracking number",addTrackingNumberLabel:"Add tracking number to {title}",addTrackingNumberHint:"Parcels finds the carrier from the number.",continuesBefore:"started before this week",continuesAfter:"continues after this week",deliveredOn:"delivered {date}",returnedOn:"returned {date}",expectedOn:"expected {date}",readyForPickupSince:"ready for pickup since {date}",waitingForPickupSince:"waiting for pickup at {point} since {date}",waitingForPickup:"Waiting for pickup",waitingForPickupAt:"Waiting for pickup at {point}",afterMissedDelivery:"after a missed delivery",fromTomorrow:"from tomorrow",fromDate:"from {date}",statusOn:"{status} on {date}",windowFrom:"from {time}",windowUntil:"until {time}",noUndatedParcels:"Every active parcel has a delivery date.",noUndatedMatch:"No parcels without a date match this filter.",tabReview:"Needs review",tabFiltered:"Filtered",tabCount:"{label} ({count})",possibleDuplicate:"Possible duplicate",suggestionTitle:"Same parcel as {parcel}?",suggestionHint:"Merge the parcel that is the same one, or keep them apart.",reasonIs:"Reason: {reason}",mergeSuggested:"Merge",mergeSuggestedLabel:"Merge {candidate} into {title}",keepApart:"Keep apart",keepApartLabel:"Keep apart: {title} and these parcels",reviewDoneMerged:"Merged. Nothing else to review.",reviewDoneKeptApart:"Kept apart. Nothing else to review.",reviewDoneNothing:"Nothing else to review.",reviewTabs:"Review lists",emptyReview:"Nothing to review.",emptyFiltered:"No filtered e-mails.",filteredHint:"E-mails the local AI classed as not about a parcel, and e-mails removed from a parcel in its details. Restore reads one again.",receivedOn:"Received {date}",noSubject:"(no subject)",mailboxOf:"Mailbox: {owner}",unverifiedSender:"Unverified sender",unverifiedSenderHint:"This e-mail didn't pass the sender checks (DKIM/DMARC). Make sure it's genuine before you accept it.",paymentRequest:"This may be a scam",paymentRequestHint:"{carrier} says it never asks for payment online. Don't pay through this e-mail: check with {carrier} on its own site or app. Accept adds only its tracking number, never a customs hold.",paymentRequestHintAny:"The carrier says it never asks for payment online. Don't pay through this e-mail: check with the carrier on its own site or app. Accept adds only its tracking number, never a customs hold.",aiSuggestionLabel:"read by the local AI",suggestion:"Suggestion",noSuggestion:"No suggestion. Use Edit to enter the details yourself.",accept:"Accept",acceptWithChanges:"Accept with changes",edit:"Edit",dismiss:"Dismiss",trustSender:"Trust this sender",trustSenderHint:"Treat e-mails from {domain} as a known sender from now on",trustQuestion:"Trust {domain}? This e-mail failed the sender checks, and anyone can send e-mail that claims to come from {domain}. Its e-mails waiting here will be added as they are.",trustConfirm:"Trust {domain}",trustedSenderNote:"You trust {domain}, but this e-mail failed the sender checks. Make sure it's genuine before you accept it.",trustDone:"Trusted {domain}.",trustDoneWith:"Trusted {domain}: {parts}.",trustAddedOne:"added 1 e-mail",trustAddedMany:"added {count} e-mails",trustRecheckOne:"reading 1 e-mail again",trustRecheckMany:"reading {count} e-mails again",trustKeptOne:"1 still needs review",trustKeptMany:"{count} still need review",listAnd:"{list} and {last}",unreadOne:"Couldn't read 1 e-mail",unreadMany:"Couldn't read {count} e-mails",unreadFrom:"{unread}, from {senders}.",unreadOthers:"others",unreadUnknownOne:"an unknown sender",unreadUnknownMany:"unknown senders",unreadHint:"Parcels tried each one several times over a few days. Try again reads them now; Dismiss leaves them unread.",unreadNewest:"Newest received {date}",unreadRetryHint:"Read these e-mails again now",unreadDismissHint:"Leave these e-mails unread. Parcels won't try them again.",retryDoneWith:"Tried again: {parts}.",retryNothing:"No e-mails were waiting to be read again.",retryReadOne:"read 1 e-mail",retryReadMany:"read {count} e-mails",retryFailedOne:"1 still couldn't be read",retryFailedMany:"{count} still couldn't be read",retryGoneOne:"1 is no longer in the mailbox",retryGoneMany:"{count} are no longer in the mailbox",senderChecks:"Sender check details",failedChecks:"Checks the AI answer failed",aiNotes:"Notes on the AI answer",aiNotesHint:"What Parcels changed in the answer while checking it. These aren't failed checks.",checkHeaders:"Authentication headers",checkServers:"Servers, in order",checkNoServer:"(no name)",checkOriginals:"Renamed by the mail provider",checkUsed:"Header used",checkUsedNone:"None",checkUsedHeader:"Header {n}",checkNoResult:"none",ignoreSender:"Ignore this sender",ignoreSenderHint:"Skip e-mails from {domain} from now on",ignoreQuestion:"Ignore every e-mail from {domain}? Parcels stops reading its e-mails, including news about parcels already added, and removes its e-mails from Needs review and Filtered. You can stop ignoring it under Filtered.",ignoreConfirm:"Ignore {domain}",dismissKnownHint:"Remove only this e-mail. Parcels keeps reading the other e-mails from {domain}.",dismissFreeMailHint:"Remove only this e-mail. Anyone can send e-mail from {domain}, so Parcels can't trust or ignore it.",ignoredSenders:"Ignored senders",ignoredSendersHint:"Parcels doesn't read e-mails from these senders. Stop ignoring one to read its recent e-mails again.",stopIgnoring:"Stop ignoring",stopIgnoringLabel:"Stop ignoring {domain}",unignoreDone:"Stopped ignoring {domain}. Parcels reads its recent e-mails again.",ignoreDone:"Parcels now ignores {domain}. You can stop ignoring it under Filtered.",restore:"Restore",clear:"Clear",clearHint:"Remove this e-mail from the list. It won't be read again.",clearAll:"Clear all",clearAllQuestion:"Clear all filtered e-mails? They won't be read again.",aiQueueOne:"1 e-mail waiting for the local AI",aiQueueMany:"{count} e-mails waiting for the local AI",aiQueueMinutes:"{queue}, about {minutes} min",aiQueueHours:"{queue}, about {hours} h",fieldKind:"Type",fieldMerchant:"Merchant",fieldCarrier:"Carrier",fieldTrackingNumber:"Tracking number",fieldTrackingNumbers:"Tracking numbers",fieldOrderNumbers:"Order numbers",fieldReference:"Shipment reference",fieldEtaStart:"Expected from",fieldEtaEnd:"Expected until",fieldWindowStart:"Time window from",fieldWindowEnd:"Time window until",fieldPickupPoint:"Pickup point",fieldPickupCode:"PIN or pickup code",fieldItems:"Items",fieldPrivate:"Private (only the owners can see it)",fieldReturnReminder:"Remind everyone 2 days before the return window closes",fieldReportReminder:"Remind everyone before the last day to report a problem",returnBy:"Return by",reportBy:"Report a problem by",returnLastDay:"last day",returnOneDayLeft:"1 day left",returnDaysLeft:"{count} days left",returnTypicalHint:"Typical for this shop; its own terms decide.",reportTypicalHint:"The marketplace's time to report a problem with the item, from its delivery; its own terms decide.",hintList:"Separate with commas or new lines.",hintItems:"One per line.",carrierAuto:"Detect automatically",carrierUnknown:"Unknown",details:"Parcel details",status:"Status",sinceDate:"since {date}",reportedDate:"reported {date}",dateNotKnown:"Date not known",dateNotKnownInline:"date not known",dayTimeNotKnown:"{day}, time not known",carrier:"Delivered by",notKnownYet:"Not known yet",trackOnline:"Track on the carrier's site",manageDelivery:"Manage delivery",trackLive:"Track live",openOrder:"Open order",openOrders:"Open your orders",opensInNewTab:"(opens in a new tab)",trackingNumber:"Tracking number",copy:"Copy",copyTrackingNumber:"Copy the tracking number",copied:"Copied.",copyFailed:"Couldn't copy automatically. The number is selected, so you can copy it yourself.",merchant:"Merchant",seller:"Sold by",parcelAppName:"Name in the Parcel app",orders:"Orders",references:"Shipment reference",items:"Items",expected:"Expected",nextAttempt:"Next attempt",timeWindow:"Time window",pickupPoint:"Pickup point",collectBy:"Collect by",typical:"typical",collectTypicalHint:"The carrier's usual time: its e-mail gave no day.",collectSoon:"Collect it soon: its carrier gives no time.",pickupMap:"Map",bringId:"Bring an ID.",pickupCode:"PIN or pickup code",showCode:"Show the code",counterHint:"Show it at the counter, or type it at the locker.",done:"Done",customs:"Customs",customsHeld:"Held at customs",customsPaid:"Customs paid",customsNothingDue:"No customs to pay",customsNothingDueShort:"Nothing to pay",payCustomsBy:"Pay customs by {date}",payCustomsHeldSince:"Pay customs, held since {date}",heldAtCustomsSince:"Held at customs since {date}",customsPayAmountBy:"Pay {amount} by {date}",customsPayAmount:"Pay {amount}",customsPayBy:"Pay by {date}",customsPay:"Payment needed",payCustoms:"Pay customs",payThrough:"Pay through {carrier}'s official site or app.",payThroughCarrier:"Pay through the carrier's official site or app.",share:"Share",shareTitle:"Share this parcel",shareNumber:"Include the tracking number",shareCode:"Include the PIN or pickup code",shareHint:"Only what's shown here is shared.",shared:"Shared.",shareFailed:"Couldn't share or copy automatically. The text is selected, so you can copy it yourself.",shareCollectFrom:"Collect from {date}",shareCollectBy:"Collect by {date}",shareAt:"At {place}",shareExpected:"Expected {date}",notReceived:"Not received?",notReceivedTitle:"Message for the shop or the carrier",notReceivedHint:"Nothing is sent: copy it into a message to the shop or the carrier.",notReceivedHello:"Hello,",notReceivedOrder:"My order {orders} from {shop}",notReceivedOrderNoShop:"My order {orders}",notReceivedShop:"My {shop} parcel",notReceivedParcel:"My parcel",notReceivedSays:"{what} shows as delivered{when}, but I haven't received it.",notReceivedWhen:" on {when}",notReceivedLeft:" ({where})",notReceivedCarrier:"Carrier: {carrier}",notReceivedNumber:"Tracking number: {number}",notReceivedAsk:"Could you please look into it?",openEmail:"Open the e-mail",packagesInShipment:"Packages",showPackage:"Show package {name}",mayHold:"May hold",mayHaveHeld:"May have held",mayHoldHint:"Due the same day, so they may be in this package. They keep their own status.",showOrder:"Show order {name}",mayBeInPackage:"May be in this package",mayBeInPackages:"May be in one of these packages",showParcel:"Show parcel {name}",parcelId:"Parcel ID",delivered:"Delivered",timeline:"Timeline",noTimeline:"No events yet.",homeTwice:"{note} twice",homeTimes:"{note} {count} times",provisional:"Provisional",provisionalHint:"Made from an order e-mail. It's completed when the shipping e-mail arrives.",archived:"Archived",private:"Private",loadingDetails:"Loading details\u2026",detailsError:"Couldn't load the details: {message}",retry:"Try again",notFound:"This parcel no longer exists.",parcelPrivate:"This parcel is private.",aiNotice:"Found by the local AI. Check the details, then confirm them.",aiFilledNotice:"Some details were filled in by the local AI. Check them, then confirm.",confirm:"Confirm",confirmLabel:"Confirm the details the local AI found",confirmFilledLabel:"Confirm the details the local AI filled in",mergedNotice:"Merged automatically ({reason}). Check that it's one parcel.",mergedNoticeNoReason:"Merged automatically. Check that it's one parcel.",mergedNoticeItems:"Merged automatically ({reason}), though its e-mails list different items. Check that it's one parcel.",mergedNoticeNoReasonItems:"Merged automatically, though its e-mails list different items. Check that it's one parcel.",inferredNotice:"Probably delivered: another parcel from this shop was delivered around the expected day. Undo if it hasn't arrived.",inferredQuietNotice:"Probably delivered: no news for three weeks. Undo if it hasn't arrived.",inferredShipmentNotice:"Probably delivered: another package of this shipment was delivered. Undo if it hasn't arrived.",markDelivered:"Mark delivered",editDate:"Edit date",checkAgain:"Check again",checkingAgain:"Checking\u2026",checkAgainHint:"Read this parcel's e-mails again, and let the local AI look for what's missing",checkAgainReadOne:"Read 1 e-mail again.",checkAgainReadMany:"Read {count} e-mails again.",checkAgainGoneOne:"1 e-mail is no longer in the mailbox.",checkAgainGoneMany:"{count} e-mails are no longer in the mailbox.",checkAgainFailedOne:"1 e-mail couldn't be downloaded or read; try again later.",checkAgainFailedMany:"{count} e-mails couldn't be downloaded or read; try again later.",checkAgainNoEmails:"This parcel has no e-mails to read again.",checkAgainQueuedOne:"The local AI is checking 1 e-mail.",checkAgainQueuedMany:"The local AI is checking {count} e-mails.",checkAgainSuggest:"What it finds waits under Needs review.",checkAgainAuto:"What it finds is added to this parcel.",checkAgainNothingForAi:"There was nothing for the local AI to fill in.",checkAgainAiOff:"The local AI is off.",mergeWith:"Merge with\u2026",split:"Split\u2026",archive:"Archive",actions:"Actions",mergeIntro:"Choose the parcel to merge into this one. Likely matches come first.",mergeChoose:"Parcel",mergeConfirm:"Merge",mergeChooseFirst:"Choose a parcel first.",mergeAnotherPackage:"Another package: {package}",mergeConflictQuestion:"These look like two packages: {first}, and {second}. Merge anyway?",mergeConflictSplit:"You can take it apart later with Split\u2026",mergeAnyway:"Merge anyway",packageDue:"due {date}",packageDelivered:"delivered {date}",dayToday:"today",dayTomorrow:"tomorrow",mergeSearch:"Search",mergeSearchPlaceholder:"Shop, item, order, number or carrier",mergeShowOlder:"Show older ({count})",mergeNoMatch:"No parcel matches the search.",noMergeCandidates:"There are no other parcels to merge with.",amazonTracking:"Amazon's tracking: delivered {when}",amazonTrackingAt:"Amazon's tracking: delivered {when} \xB7 {place}",amazonRulesOut:"Amazon's tracking rules this out: delivered at another time",amazonPointsElsewhere:"Amazon's tracking points to another package",numberTail:"No.\xA0{tail}",orderTail:"Order\xA0{tail}",splitIntro:"Choose what to move to a new parcel.",splitConfirm:"Split off",splitHint:"Choose at least one, but not all of them.",archiveQuestion:"Archive this parcel? It no longer counts as active.",dateEndBeforeStart:"The end date is before the start date.",dateEndWithoutStart:"Set a start date too.",windowEndBeforeStart:"The time window must end after it starts.",actionFailed:"That didn't work: {message}",dayAtTime:"{day} at {time}",originsTitle:"E-mails ({count})",originsAndUpdatesTitle:"E-mails and updates ({count})",originsHint:"What each e-mail and source said and added to this parcel, oldest first.",originEmail:"E-mail",originEdits:"Changed by hand",factShop:"Shop: {name}",factSeller:"Sold by {name}",factSentBy:"Sent by {name}",factShipment:"Shipment {n}/{total}",factCarrierNumber:"{carrier} No.\xA0{tail}",factReference:"Reference {tail}",factPickup:"Pickup: {place}",factName:"Name: {name}",originItems:"Items",originAiAll:"read by the local AI",originAiPart:"partly read by the local AI",originRepeats:"{count} more from {sender}",originRepeatsLatest:"latest: {said}",moveToNewParcel:"Move to a new parcel",moveToNewParcelLabel:"Move to a new parcel: {row}",removeFromParcels:"Remove from Parcels",removeFromParcelsLabel:"Remove from Parcels: {row}",splitBlockedNothingLeft:"Can't move: nothing else would be left in this parcel.",splitBlockedShared:"Can't move: it shares the tracking number or shipment with other e-mails here.",splitBlockedOther:"Can't move this one to a new parcel.",movedNotice:"Moved to a new parcel.",movedBackNotice:"Moved back into this parcel.",mergeUndoneNotice:"Merge undone.",removedNotice:"Removed from Parcels. It's listed under Filtered in Needs review.",removedGoneNotice:"Removed from Parcels. Nothing else was left in this parcel, so it's gone. Undo reads the e-mail again.",restoredNotice:"Restored. The e-mail was read again.",restoredElsewhereNotice:"Restored. The e-mail was read again into another parcel.",restoredReviewNotice:"Restored. The e-mail is no longer in the mailbox, so it waits under Needs review.",restoredNoParcelNotice:"Restored. The e-mail was read again, but it isn't part of a parcel now. Look under Needs review.",showOtherParcel:"Show",showOtherParcelLabel:"Show that parcel",removedFromParcel:"Removed from a parcel",addTitle:"Add parcel",addSubmit:"Add",addAlreadyTracked:"This number is already tracked; it stays as it is.",trackingRequired:"Enter a tracking number.",trackingInvalid:"Enter a tracking number of 5 to 40 letters and digits, with at least one digit.",returnBadge:"Return",privateReturn:"Private return",returnTo:"Return to {merchant}",returnPlain:"Return",returnPickup:"Return pickup",returnPickedUp:"Return picked up",returnReceived:"Received by the shop",returnStarted:"Return started",pickupOn:"pickup {date}",pickedUpOn:"picked up {date}",returnStartedOn:"started {date}",receivedByShopLabel:"received by the shop",pickupRuleEmail:"date from the e-mail",pickupRuleNextWorkingDay:"the e-mail says the next working day",pickupRuleAssumed:"usually the working day after the e-mail",returnDetails:"Return details",pickup:"Pickup",returnStartedDay:"Started",returnCarrier:"Carrier",returnSentBackFrom:"Original delivery",returnEmails:"E-mails",returnId:"Return ID",returnNotFound:"This return no longer exists.",returnHint:"Items you send back to a shop. Their parcel keeps its delivery; the return shows on its pickup day.",returnPickedUpAt:"Picked up",markPickedUp:"Mark picked up",undoPickedUpLabel:"Undo marking the return to {title} picked up",removeReturn:"Remove",removeReturnQuestion:"Remove this return? Its e-mails won't be read again, and a delivery worked out only from it is undone.",inferredReturnNotice:"Probably delivered: you're sending its items back. Undo if it hasn't arrived."},us={ordered:"Ordered",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",exception:"Problem with delivery",ready_for_pickup:"Ready for pickup",returned:"Returned to sender",cancelled:"Cancelled"},ps={neighbour:"with a neighbour",mailbox:"in the mailbox",door:"at the door",reception:"at reception",garage:"in the garage",locker:"in a locker"},lr={order:"Order confirmation",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",ready_for_pickup:"Ready for pickup",delayed:"Delayed",customs:"Held at customs",return:"Returned to sender",customer_return:"Return pickup",cancelled:"Cancelled",code:"Delivery code",not_parcel:"Not about a parcel",unknown:"Unknown"},hs={parser:"E-mail",ai:"Local AI",manual:"Added by hand",seventeentrack:"17TRACK",parcelapp:"Parcel app",inferred:"Inferred from another delivery",inferred_return:"Inferred from a return",inferred_shipment:"Inferred from another package",quiet:"No news for three weeks",home:"Home Assistant"},ms={doorbell:"Doorbell rang",camera:"Package seen",sensor:"Sensor triggered"},fs={unknown_sender:"Unknown sender",not_aligned:"The sender's domain isn't authenticated (DKIM/DMARC)",no_auth_header:"No authentication results in the e-mail",untrusted_authserv:"Authentication results from an unknown server",multiple_auth_results:"More than one set of authentication results, so it can't tell which is real",low_confidence:"Not sure about the details",unknown_format:"Unknown e-mail format",ai_suggestion:"Read by the local AI",ai_fill:"The local AI found details the parser missed",ai_unavailable:"The local AI wasn't available",ai_timeout:"The local AI took too long on this e-mail",ai_rejected:"The local AI's answer didn't pass the checks",restored:"Moved back from Filtered",payment_request:"A payment request from a carrier that never asks for payment online",order_news:"The shop names no package, and all the order's packages are still on their way"},gs={not_a_mapping:"The answer isn't a JSON object. Nothing in it is used.",kind_invalid:"The kind is missing, or isn't a kind Parcels knows. Nothing in the answer is used.",merchant_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',carrier_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',order_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_point_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_code_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_invalid:"The field is neither a list nor a text.",order_numbers_invalid:"The field is neither a list nor a text.",items_invalid:"The field is neither a list nor a text.",tracking_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",order_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",items_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",tracking_invalid:"A tracking number isn't text, isn't 4 to 40 letters and digits (spaces, dashes and dots aside), or fails its carrier's format or check digit.",tracking_not_in_email:"A tracking number isn't in the e-mail, nor a miscopy of exactly one number in it.",tracking_is_order:"A tracking number is the order number: the e-mail labels it so, or the AI also gave it as an order number and its format doesn't name its carrier.",tracking_is_pickup_code:"The e-mail writes a tracking number only as a delivery or pickup code.",tracking_is_other_number:"The e-mail labels a tracking number as a phone, tax or bank number.",order_invalid:"An order number isn't text, has more than 60 characters, or doesn't have 3 to 40 letters and digits, at least one of them a digit.",order_not_in_email:"An order number isn't in the e-mail, nor a miscopy of exactly one number in it.",order_is_part:"An order number is only part of longer, hyphen- or slash-joined numbers, and not exactly one of them can be an order number.",order_is_tracking:"A tracking number whose format names its carrier was also given as an order number, which the e-mail calls it.",order_is_pickup_code:"The e-mail writes an order number only as a delivery or pickup code.",pickup_code_invalid:"The pickup code isn't text, has more than 20 characters, or isn't 3 or more letters and digits, spaces and hyphens aside.",pickup_code_not_in_email:"The pickup code isn't in the e-mail.",pickup_code_is_number:"The pickup code equals a tracking or order number.",pickup_point_invalid:"The pickup point isn't plain text, or has more than 120 characters.",merchant_invalid:"The merchant isn't plain text, or has more than 60 characters.",item_invalid:"An item isn't plain text.",carrier_unknown:"The carrier isn't text, or isn't a carrier Parcels knows.",carrier_not_in_email:"The carrier didn't send the e-mail, and the e-mail neither names it nor has a number whose format identifies it as that carrier's.",eta_start_unparsed:"A date can't be read.",eta_end_unparsed:"A date can't be read.",eta_start_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_before_start:"The last delivery day is before the first.",eta_not_delivery_date:"The date overlaps no delivery date in the e-mail, and it had passed when the e-mail arrived or the e-mail gives it as another date: a deadline, or an order, shipping, offer or replaced date.",eta_not_in_text:"The e-mail has no date, weekday or span at all. A delivery today, in an out-for-delivery e-mail, is allowed.",eta_is_mail_day:"In an order or shipping e-mail, the date is the day the e-mail arrived, and no delivery phrase in its subject or text gives that day, nor a sentence saying the customer receives the parcel that day.",window_start_unparsed:"A time can't be read.",window_end_unparsed:"A time can't be read.",window_end_before_start:"The time window doesn't end after it starts.",window_without_date:"A time window comes without a date.",not_parcel_has_tracking:"The answer says the e-mail isn't about a parcel, but gives a tracking number, or the e-mail has one whose format identifies it."},_s={tracking_added_by_detector:"Parcels' own detector added a tracking number that the e-mail writes.",pickup_code_from_text:"The e-mail's only delivery or pickup code was used, as the answer gave none that the e-mail writes.",item_recommended:"Products the e-mail lists only under Buy again or Recommended for you were dropped.",item_is_number:"An item that was the parcel's tracking or order number, code or reference was dropped.",item_is_carrier_label:"In a carrier's e-mail, an item that only names the sender, the carrier or the shipper was dropped, such as Envios Exemplo in your Envios Exemplo package.",item_placeholder:"A generic placeholder given as an item, such as Item 1, was dropped.",item_fragment:"Pieces of a promotion or a footer given as items, such as Recomende or e ganhe, were dropped.",item_size_or_label:"A size alone, such as S or 38, or a label of the shop's item table, such as TAMANHO: Azul-M, given as an item was dropped.",kind_from_text:"The e-mail's words give a different status from the answer's, and theirs was used.",pickup_only_offered:"Ready for pickup, while the e-mail only offers pickup points to choose from, was read as the status its words give, else as shipped.",out_for_delivery_not_today:"Out for delivery, with a later delivery date and no such words in the e-mail, was read as in transit.",eta_dropped_for_kind:"A date was dropped, as no delivery is pending in e-mails of this kind.",eta_from_text:"The date by the e-mail's delivery words was used, as the answer gave another date or none.",order_moved_to_tracking:"An order number was the parcel's tracking number: in a carrier's e-mail, or given as both, as a number whose format names its carrier, while the e-mail doesn't call it an order.",order_from_text:"An order number was taken as the e-mail writes it: the whole joined number, or a miscopy repaired.",tracking_from_text:"A miscopied tracking number was replaced by the e-mail's own.",merchant_is_carrier:"The shop given was this e-mail's carrier, so it was dropped.",carrier_unproven:"The shop, such as Amazon, was given as the carrier without proof that it delivers, so the carrier was left empty.",merchant_from_sender_name:"A shop given as a domain was named from the sender's name.",merchant_from_text:"A shop given as a domain was named from a line of the e-mail.",merchant_whole_words:"A shop's name cut in the middle of a word was completed: from the sender's name when that holds it, else from the e-mail's own words.",pickup_point_not_pickup:"An address the e-mail doesn't give as a pickup point was dropped.",pickup_point_generic:"A generic pickup point, such as a branch, was dropped."},bs={tracking_number:"Tracking numbers",order_number:"Order numbers",reference:"References",code:"Codes and PINs",item:"Items",pickup_point:"Pickup points",name:"Names",address:"Addresses",email_address:"E-mail addresses",phone_number:"Phone numbers",postcode:"Postcodes",other_number:"Other numbers",link:"Links",image:"Images",attachment:"Attachments"},ys={full:"One of your people, by the full name",ask:"Maybe one of your people: Parcels would ask",ambiguous:"Fits several of your people, or only an initial",other:"Someone who isn't one of your people",conflict:"Different people in different fields"},vs={leak:"Some of its personal data would have stayed in the sample.",different_reading:"The sample didn't read the same as the e-mail.",number:"One of its numbers couldn't be replaced by a made-up one of the same format.",unreadable:"Parcels couldn't read the sample back.",unreadable_as_sent:"Parcels can't read this e-mail as it was sent: its text there is empty, or much shorter than in your mailbox."},bn={unreadable_as_sent:"Parcels can't read this e-mail as it was sent: its text as sent is empty."},yn={same_number:"same tracking number",same_merchant_eta:"same shop and delivery date",same_merchant_day:"same shop, delivered on the expected day",box_more:"same shop, expected the same day",same_merchant_domain:"the shop's tracked shipment followed its order",same_order:"same order",same_reference:"same shipment reference",amazon_tracking:"Amazon's tracking matches the carrier's times",parcel_switch:"the Parcel app switched Amazon's tracking to the carrier's number",relay:"the shop relayed the carrier's news",same_merchant:"the carrier's e-mails name the shop"};function p(t,e){return t.replace(/\{(\w+)\}/g,(r,n)=>Object.hasOwn(e,n)?String(e[n]):r)}var ql=/^Validation error:\s*/,Kl=/[.!?\u2026:;)\]"'\u201d\u2019]$/u;function ws(t){let e=t.replace(ql,"").trim()||t.trim();return Kl.test(e)?e:`${e}.`}function B(t){if(typeof t=="string"&&t.trim())return ws(t);if(t&&typeof t=="object"){let e=t.message;if(typeof e=="string"&&e.trim())return ws(e);let r=t.code;if(typeof r=="string"&&r.trim())return r}return i.unknownError}function ks(t){return!!t&&typeof t=="object"&&t.translation_key==="not_allowed"}var Gl=["a[href]","button:not([disabled])","input:not([disabled]):not([type='hidden'])","select:not([disabled])","textarea:not([disabled])","[tabindex]:not([tabindex='-1'])"].join(",");function Vl(t){return[...t.querySelectorAll(Gl)].filter(e=>!e.closest("[hidden], [inert]")&&e.getClientRects().length>0)}function xs(t,e){if(t.key!=="Tab"||t.altKey||t.ctrlKey||t.metaKey)return;let r=Vl(e),n=r[0],s=r[r.length-1];if(!n||!s){t.preventDefault(),e.focus();return}let o=e.getRootNode().activeElement,d=o instanceof HTMLElement&&e.contains(o)&&o!==e;t.shiftKey&&(!d||o===n)?(t.preventDefault(),s.focus()):!t.shiftKey&&(!d||o===s)&&(t.preventDefault(),n.focus())}var Yl="parcels-error",$s="parcels-open-parcel",Ss="parcels-open-return",Ts="parcels-test-email",q=class extends xe{static properties={hass:{attribute:!1},_open:{state:!0},_busy:{state:!0},_error:{state:!0}};_returnFocus=null;_pressedBackdrop=!1;_hadFocus=!1;_focusPlan=[];_session=0;constructor(){super(),this.hass=void 0,this._open=!1,this._busy=!1,this._error=null}render(){return l`<dialog
      aria-labelledby="dialog-title"
      @close=${this._onClose}
      @keydown=${this._onKeyDown}
      @pointerdown=${this._onPointerDown}
      @click=${this._onClick}
    >
      ${this._open?this.renderContent():c}
    </dialog>`}renderContent(){return c}canLightDismiss(){return!this._busy}dialogClosed(){}handleEscape(){return!1}get isOpen(){return this._open}async showDialog(e){this._session+=1,this._returnFocus=e,this._focusPlan=[],this._open=!0,this._busy=!1,this._error=null,await this.updateComplete;let r=this._dialog();!r||!this._open||!this.isConnected||(r.open||r.showModal(),this.focusInDialog("[data-autofocus]"))}closeDialog(){let e=this._dialog();e?.open&&e.close(),this._finishClose(!0)}focusInDialog(e){let r=this.renderRoot.querySelector(`dialog ${e}`);return r?.focus(),r!==null}async focusFirstAfterRender(e){this._focusPlan=e,await this.updateComplete,this._open&&e.some(r=>this.focusInDialog(r))}planFocus(e){this._focusPlan=e}async focusAfterRender(e,r){await this.updateComplete,this._open&&!this.focusInDialog(e)&&r&&this.focusInDialog(r)}async runAction(e,r,n){if(this._busy)return;let s=this._session;this._busy=!0,this._error=null;try{await e(),this._open&&this._session===s&&r?.()}catch(a){let o=p(i.actionFailed,{message:B(a)});this._open&&this._session===s?n?n(o):this._error=o:this.dispatchEvent(new CustomEvent(Yl,{detail:o}))}finally{this._session===s&&(this._busy=!1)}}disconnectedCallback(){super.disconnectedCallback(),this._finishClose(!1)}willUpdate(e){this._hadFocus=this._open&&!!this.shadowRoot?.activeElement}updated(e){this._hadFocus&&this._open&&!this.shadowRoot?.activeElement&&[...this._focusPlan,"[data-autofocus]"].some(r=>this.focusInDialog(r)),this._hadFocus=!1}_dialog(){return this.renderRoot.querySelector("dialog")}_finishClose(e){if(!this._open)return;let r=this._returnFocus;this._returnFocus=null,this._open=!1,this._busy=!1,this._error=null,this._pressedBackdrop=!1,this._focusPlan=[],this.dialogClosed(),e&&r?.()}_onClose(e){let r=e.currentTarget;e.target===r&&!r.open&&this._finishClose(!0)}_onKeyDown(e){if(e.key==="Escape"&&this.handleEscape()){e.preventDefault(),e.stopPropagation();return}xs(e,e.currentTarget)}_onPointerDown(e){this._pressedBackdrop=e.target===e.currentTarget}_onClick(e){let r=this._pressedBackdrop&&e.target===e.currentTarget;this._pressedBackdrop=!1,r&&this.canLightDismiss()&&this.closeDialog()}};var Ql=/^(\d{4})-(\d{2})-(\d{2})$/,Zl=/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)(?:[.,](\d+))?(Z|[+-]\d{2}(?::?\d{2})?)?$/i,Jl=[31,28,31,30,31,30,31,31,30,31,30,31];function Xl(t){return t%4===0&&t%100!==0||t%400===0}function ed(t,e){return e===2&&Xl(t)?29:Jl[e-1]??0}function ur(t){if(typeof t!="string")return null;let e=Ql.exec(t);if(!e)return null;let r=Number(e[1]),n=Number(e[2]),s=Number(e[3]);return n<1||n>12||s<1||s>ed(r,n)?null:{year:r,month:n,day:s}}function ne(t){return ur(t)!==null}function dr(t){let e=ur(t);if(!e)throw new RangeError(`Not a YYYY-MM-DD date: ${t}`);return e}function cr({year:t,month:e,day:r}){let n=e<=2?t-1:t,s=Math.floor(n/400),a=n-s*400,o=(e+9)%12,d=Math.floor((153*o+2)/5)+r-1,u=a*365+Math.floor(a/4)-Math.floor(a/100)+d;return s*146097+u-719468}function td(t){let e=t+719468,r=Math.floor(e/146097),n=e-r*146097,s=Math.floor((n-Math.floor(n/1460)+Math.floor(n/36524)-Math.floor(n/146096))/365),a=n-(365*s+Math.floor(s/4)-Math.floor(s/100)),o=Math.floor((5*a+2)/153),d=a-Math.floor((153*o+2)/5)+1,u=o<10?o+3:o-9;return{year:s+r*400+(u<=2?1:0),month:u,day:d}}function rd({year:t,month:e,day:r}){return`${String(t).padStart(4,"0")}-${String(e).padStart(2,"0")}-${String(r).padStart(2,"0")}`}function ie(t,e){return rd(td(cr(dr(t))+e))}function ee(t,e){return cr(dr(e))-cr(dr(t))}function nd(t){return((cr(dr(t))+3)%7+7)%7}function Me(t){return ie(t,-nd(t))}function Ps(t){return Array.from({length:7},(e,r)=>ie(t,r))}function k(t,e){return t<e?-1:t>e?1:0}function Es(t,e){return k(t,e)>=0?t:e}function z(t){if(typeof t!="string")return null;let e=Zl.exec(t.trim());if(!e)return null;let[,r,n,s,a]=e;if(!r||!n||!ne(r))return null;let o=s?`.${s.slice(0,3).padEnd(3,"0")}`:"",d="Z";if(a&&a.toUpperCase()!=="Z"){let h=a.slice(1).replace(":","").padEnd(4,"0");d=`${a[0]}${h.slice(0,2)}:${h.slice(2,4)}`}let u=Date.parse(`${r}T${n}${o}${d}`);return Number.isNaN(u)?null:u}var Rs=new Map;function id(t){let e=Rs.get(t);if(!e){let r={calendar:"gregory",numberingSystem:"latn",year:"numeric",month:"2-digit",day:"2-digit"};try{e=new Intl.DateTimeFormat("en-US",{...r,timeZone:t})}catch{e=new Intl.DateTimeFormat("en-US",{...r,timeZone:"UTC"})}Rs.set(t,e)}return e}function P(t,e){if(ne(t))return t;let r=z(t);if(r===null)return null;let n="",s="",a="";for(let d of id(e).formatToParts(r))d.type==="year"?n=d.value:d.type==="month"?s=d.value:d.type==="day"&&(a=d.value);let o=`${n.padStart(4,"0")}-${s}-${a}`;return ne(o)?o:null}function sd(t){return[...new Set(t)]}function As(t){return sd(t.split(/[\n,;]+/).map(e=>e.trim()).filter(Boolean))}function ad(t){return t.split(/\r?\n/).map(e=>e.trim()).filter(Boolean)}var od=/[\s\-.\u00ad\u200b-\u200d\u2010-\u2015\u2060\u2212\ufeff]/g,ld=/^[0-9A-Za-z]{9}_\d{1,2}$/;function Cs(t){let e=t.replace(od,"");return e?ld.test(e)||/^[0-9A-Za-z]{5,40}$/.test(e)&&/\d/.test(e)?null:i.trackingInvalid:i.trackingRequired}function Te(t){let e=/^(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?$/.exec((t??"").trim());if(!e)return null;let r=Number(e[1]),n=Number(e[2]);return r>23||n>59?null:`${String(r).padStart(2,"0")}:${String(n).padStart(2,"0")}`}function ge(t){let e=t.trim();return e||null}function dd(t,e){return e&&!t?i.dateEndWithoutStart:t&&e&&k(e,t)<0?i.dateEndBeforeStart:null}function cd(t,e){let r=Te(t),n=Te(e);return r&&n&&n<=r?i.windowEndBeforeStart:null}function Ms(t){return{eta_start:t.eta_start??"",eta_end:t.eta_end??"",window_start:Te(t.window_start)??"",window_end:Te(t.window_end)??""}}function pr(t){let e=dd(t.eta_start,t.eta_end);if(e)return{message:e,field:e===i.dateEndWithoutStart?"eta_start":"eta_end"};let r=cd(t.window_start,t.window_end);return r?{message:r,field:"window_end"}:null}function Ls(t,e){return{parcel_id:t,eta_start:ge(e.eta_start),eta_end:ge(e.eta_end),window_start:Te(e.window_start),window_end:Te(e.window_end)}}var Os="shipped";function vn(t){return{kind:t?.kind||Os,merchant:t?.merchant??"",carrier:t?.carrier??"",tracking_numbers:(t?.tracking_numbers??[]).join(", "),order_numbers:(t?.order_numbers??[]).join(", "),eta_start:t?.eta_start??"",eta_end:t?.eta_end??"",window_start:Te(t?.window_start)??"",window_end:Te(t?.window_end)??"",pickup_point:t?.pickup_point??"",pickup_code:t?.pickup_code??"",items:(t?.items??[]).join(`
`),reference:t?.reference??""}}function Ns(t){return{kind:t.kind.trim()||Os,merchant:ge(t.merchant),carrier:ge(t.carrier),tracking_numbers:As(t.tracking_numbers),order_numbers:As(t.order_numbers),eta_start:ge(t.eta_start),eta_end:ge(t.eta_end),window_start:Te(t.window_start),window_end:Te(t.window_end),pickup_point:ge(t.pickup_point),pickup_code:ge(t.pickup_code),items:ad(t.items),reference:ge(t.reference)}}function Is(t){let e=t.tracking_number.trim();if(!e)return null;let r={tracking_number:e},n=ge(t.carrier);n&&(r.carrier=n);let s=ge(t.merchant);return s&&(r.merchant=s),t.private&&(r.private=!0),r}function wn(t,e){return t.length>0&&t.length<e}var ud="https://github.com/fratei/ha-parcels";function O(t,e){customElements.get(t)||customElements.define(t,e)}function Ue(t,e,r){let n=window;Array.isArray(n.customCards)||(n.customCards=[]);let s=n.customCards;s.some(a=>a?.type===t)||s.push({type:t,name:e,description:r,preview:!0,documentationURL:ud})}var N=R`
  :host {
    display: block;
    color: var(--primary-text-color, #212121);
  }
  :host([hidden]),
  [hidden] {
    display: none !important;
  }
  :host([dark]) {
    color-scheme: dark;
  }
  :host(:dir(rtl)) .flip {
    transform: scaleX(-1);
  }

  .header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 12px;
    padding: 12px 16px 8px;
  }
  .title {
    flex: 1 1 auto;
    min-width: 0;
    margin: 0;
    font-size: var(--ha-card-header-font-size, 1.25rem);
    font-weight: 500;
    line-height: 1.3;
    overflow-wrap: anywhere;
  }
  .content {
    padding: 0 16px 16px;
  }
  .header + .content {
    padding-top: 4px;
  }
  .content:first-child {
    padding-top: 16px;
  }

  button {
    font: inherit;
    color: inherit;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    box-sizing: border-box;
    min-height: 36px;
    padding: 0 14px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 18px;
    background: transparent;
    color: var(--primary-color, #03a9f4);
    font-size: 0.875rem;
    font-weight: 500;
    line-height: 1.2;
    cursor: pointer;
    --mdc-icon-size: 18px;
  }
  .btn:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
  }
  .btn.primary {
    border-color: transparent;
    background: var(--primary-color, #03a9f4);
    color: var(--text-primary-color, #fff);
  }
  .btn.primary:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 85%, #000);
  }
  /* Reds that keep 4.5:1: as text on the card, light or dark, and under white text. */
  .btn.danger {
    color: var(--error-color, #db4437);
    color: color-mix(in srgb, var(--error-color, #db4437) 70%, var(--primary-text-color, #212121));
  }
  .btn.danger.primary {
    background: var(--error-color, #db4437);
    background: color-mix(in srgb, var(--error-color, #db4437) 85%, #000);
    color: var(--text-primary-color, #fff);
  }
  .btn.danger.primary:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--error-color, #db4437) 70%, #000);
  }
  .icon-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: none;
    width: 36px;
    height: 36px;
    padding: 0;
    border: none;
    border-radius: 50%;
    background: transparent;
    color: var(--secondary-text-color, #727272);
    cursor: pointer;
    --mdc-icon-size: 20px;
  }
  .icon-btn:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, currentColor 12%, transparent);
  }
  .link-btn {
    min-height: 24px;
    padding: 2px 4px;
    border: none;
    border-radius: 4px;
    background: none;
    color: var(--primary-color, #03a9f4);
    font-size: inherit;
    font-weight: 500;
    text-decoration: underline;
    cursor: pointer;
  }
  /* Links styled as buttons: the order page of a shop. */
  a.btn {
    text-decoration: none;
  }
  a.link-btn {
    display: inline-flex;
    align-items: center;
    box-sizing: border-box;
  }
  .btn:disabled,
  .icon-btn:disabled,
  .link-btn:disabled,
  [aria-disabled="true"] {
    opacity: 0.5;
    cursor: default;
  }
  a {
    color: var(--primary-color, #03a9f4);
  }
  :is(button, a, input, select, textarea, [tabindex]):focus-visible {
    outline: 2px solid var(--primary-color, #03a9f4);
    outline-offset: 2px;
  }

  input:not([type="checkbox"]),
  select,
  textarea {
    box-sizing: border-box;
    width: 100%;
    min-height: 40px;
    padding: 8px 10px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 8px;
    background: var(--card-background-color, var(--ha-card-background, #fff));
    color: var(--primary-text-color, #212121);
    font: inherit;
  }
  textarea {
    min-height: 80px;
    resize: vertical;
  }
  input[type="checkbox"] {
    flex: none;
    width: 18px;
    height: 18px;
    margin: 0;
    accent-color: var(--primary-color, #03a9f4);
  }
  [aria-invalid="true"] {
    border-color: var(--error-color, #db4437) !important;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .field-label {
    font-size: 0.875rem;
    color: var(--secondary-text-color, #727272);
  }
  .hint {
    margin: 0;
    font-size: 0.8125rem;
    color: var(--secondary-text-color, #727272);
  }
  .check-row {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 36px;
    cursor: pointer;
  }
  .form-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr));
    gap: 12px;
  }
  .form-grid .wide {
    grid-column: 1 / -1;
  }
  .row-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 12px;
  }

  .badge {
    --badge-color: var(--secondary-text-color, #727272);
    display: inline-flex;
    flex: none;
    align-items: center;
    gap: 2px;
    box-sizing: border-box;
    min-height: 18px;
    padding: 0 6px;
    border: 1px solid color-mix(in srgb, var(--badge-color) 55%, transparent);
    border-radius: 9px;
    background: color-mix(in srgb, var(--badge-color) 18%, transparent);
    color: var(--primary-text-color, #212121);
    font-size: 0.6875rem;
    font-weight: 600;
    line-height: 16px;
    white-space: nowrap;
    --mdc-icon-size: 14px;
  }
  .badge.ai {
    --badge-color: var(--purple-color, #926bc7);
  }
  .badge.warning {
    --badge-color: var(--warning-color, #ffa600);
  }
  .badge.info {
    --badge-color: var(--info-color, #039be5);
  }
  /* The returns colour (RETURN_COLOR in returns.ts). */
  .badge.return {
    --badge-color: var(--pink-color, #e91e63);
  }

  .alert {
    --alert-color: var(--info-color, #039be5);
    display: flex;
    align-items: flex-start;
    gap: 8px;
    margin: 8px 0;
    padding: 8px 12px;
    border-inline-start: 4px solid var(--alert-color);
    border-radius: 8px;
    background: color-mix(in srgb, var(--alert-color) 12%, transparent);
    font-size: 0.875rem;
    overflow-wrap: anywhere;
    --mdc-icon-size: 20px;
  }
  .alert.error {
    --alert-color: var(--error-color, #db4437);
  }
  .alert.warning {
    --alert-color: var(--warning-color, #ffa600);
  }
  .alert .grow {
    flex: 1 1 auto;
    min-width: 0;
    align-self: center;
  }
  .alert .btn {
    flex: none;
    overflow-wrap: normal;
  }
  .alert .icon-btn {
    width: 28px;
    height: 28px;
    margin: -4px -6px -4px 0;
  }
  .banners {
    padding: 0 16px;
  }
  .banners:first-child {
    padding-top: 16px;
  }
  .banners .alert {
    margin: 0 0 8px;
  }
  .muted {
    color: var(--secondary-text-color, #727272);
  }
  .empty {
    margin: 0;
    padding: 12px 0;
    color: var(--secondary-text-color, #727272);
    text-align: center;
  }
  /* A choice among a few, as the week's filters: a pill that shows when it's on. */
  .filter-btn {
    min-height: 32px;
    padding: 0 12px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 16px;
    background: transparent;
    color: var(--primary-text-color, #212121);
    font-size: 0.8125rem;
    font-weight: 500;
    cursor: pointer;
  }
  .filter-btn:hover {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
  }
  .filter-btn[aria-pressed="true"] {
    border-color: transparent;
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, transparent);
    color: var(--primary-color, #03a9f4);
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    padding: 0;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
    border: 0;
  }
`,ht=R`
  .chip {
    --chip-color: var(--secondary-text-color, #727272);
    display: flex;
    flex-direction: column;
    box-sizing: border-box;
    min-width: 0;
    border-inline-start: 4px solid var(--chip-color);
    border-radius: 8px;
    overflow: hidden;
    background: var(--secondary-background-color, #f2f2f2);
    background: color-mix(
      in srgb,
      var(--chip-color) 14%,
      var(--card-background-color, var(--ha-card-background, #fff))
    );
    color: var(--primary-text-color, #212121);
  }
  .chip.cont-before {
    border-start-start-radius: 0;
    border-end-start-radius: 0;
  }
  .chip.cont-after {
    border-start-end-radius: 0;
    border-end-end-radius: 0;
  }
  .chip.returned {
    border-inline-start-style: dashed;
    background: transparent;
    outline: 1px dashed var(--divider-color, rgba(0, 0, 0, 0.12));
    outline-offset: -1px;
  }
  .chip.returned .chip-title {
    color: var(--secondary-text-color, #727272);
    font-weight: 400;
  }
  /* A customer return: its icon says so without the colour; faded once done. */
  .chip.return .ret-icon {
    flex: none;
    color: var(--chip-color);
    --mdc-icon-size: 20px;
  }
  .chip.return.done {
    background: color-mix(
      in srgb,
      var(--chip-color) 6%,
      var(--card-background-color, var(--ha-card-background, #fff))
    );
  }
  .chip-main {
    display: flex;
    align-items: center;
    box-sizing: border-box;
    width: 100%;
    min-width: 0;
    min-height: 40px;
    margin: 0;
    padding: 4px 8px;
    border: none;
    border-radius: 0;
    background: none;
    color: inherit;
    font: inherit;
    text-align: start;
  }
  button.chip-main {
    cursor: pointer;
  }
  button.chip-main:focus-visible {
    outline-offset: -2px;
  }
  button.chip-main:hover {
    background: color-mix(in srgb, var(--chip-color) 12%, transparent);
  }
  .chip-row {
    display: flex;
    flex: 1 1 auto;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .chip-text {
    display: flex;
    flex: 1 1 auto;
    flex-direction: column;
    min-width: 0;
  }
  .chip-flag,
  .chip-title,
  .chip-meta,
  .chip-items {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  /*
   * Why it needs attention ("Late · expected Tue 14"), in a red that keeps
   * 4.5:1 on every chip colour, light or dark.
   */
  .chip-flag {
    font-size: 0.75rem;
    font-weight: 600;
    line-height: 1.3;
    color: var(--primary-text-color, #212121);
    color: color-mix(in srgb, var(--error-color, #db4437) 40%, var(--primary-text-color, #212121));
  }
  .chip-title {
    font-size: 0.875rem;
    font-weight: 500;
    line-height: 1.3;
  }
  .chip-line {
    display: flex;
    align-items: baseline;
    gap: 6px;
    min-width: 0;
  }
  .chip-meta {
    flex: 1 1 auto;
    min-width: 0;
    font-size: 0.75rem;
    line-height: 1.3;
    color: var(--secondary-text-color, #727272);
  }
  .chip-pin {
    flex: none;
    font-size: 0.75rem;
    font-weight: 600;
    line-height: 1.3;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .chip-items {
    font-size: 0.75rem;
    line-height: 1.3;
  }
  /* A box's orders: the names take the ellipsis, the "+N" stays (#48). */
  .chip-items.orders {
    display: flex;
    gap: 0.25em;
    min-width: 0;
  }
  .chip-orders {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .chip-more {
    flex: none;
  }
  .chip-title.unknown,
  .chip-items.unknown {
    color: var(--secondary-text-color, #727272);
    font-style: italic;
    font-weight: 400;
  }
  .chip-items.possibly {
    font-style: italic;
  }
  /*
   * What a box may hold (#46): the names take the ellipsis and the "+N"
   * stays; where they don't fit, as in a narrow week column, only how many.
   * Orders not confirmed once the box came read muted, never as delivered.
   */
  .chip-hold {
    display: block;
    container-type: inline-size;
    min-width: 0;
    font-size: 0.75rem;
    font-style: italic;
    line-height: 1.3;
  }
  .chip-hold.unconfirmed {
    color: var(--secondary-text-color, #727272);
  }
  .may-full {
    display: flex;
    gap: 0.25em;
    min-width: 0;
  }
  .may-short {
    display: none;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  @container (max-width: 160px) {
    .chip-hold:not(.long) .may-full {
      display: none;
    }
    .chip-hold:not(.long) .may-short {
      display: block;
    }
  }
  @container (max-width: 280px) {
    .chip-hold.long .may-full {
      display: none;
    }
    .chip-hold.long .may-short {
      display: block;
    }
  }
  .cont {
    flex: none;
    color: var(--chip-color);
    font-weight: 700;
  }
  .check {
    flex: none;
    color: var(--success-color, #43a047);
    font-weight: 700;
  }
  .lock {
    flex: none;
    color: var(--secondary-text-color, #727272);
    --mdc-icon-size: 16px;
  }
  .merge-note {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 2px 4px;
    padding: 0 8px 4px;
    font-size: 0.75rem;
    --mdc-icon-size: 14px;
  }
  .merge-note ha-icon {
    color: var(--warning-color, #ffa600);
  }
  .merge-note .merge-label {
    flex: 1 1 auto;
    font-weight: 500;
  }
  .merge-note .merge-detail {
    color: var(--secondary-text-color, #727272);
    font-weight: 400;
    overflow-wrap: anywhere;
  }
`,hr=R`
  :host([appearance="plain"]) ha-card {
    border: none;
    border-radius: 0;
    background: none;
    box-shadow: none;
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
  :host([appearance="plain"]) .header {
    padding: 0 0 8px;
  }
  :host([appearance="plain"]) .content,
  :host([appearance="plain"]) .header + .content,
  :host([appearance="plain"]) .content:first-child,
  :host([appearance="plain"]) .banners,
  :host([appearance="plain"]) .banners:first-child {
    padding: 0;
  }
  :host([appearance="plain"]) ha-card .chip {
    border-inline-start: none;
    border-radius: var(--parcels-row-radius, 16px);
    background: var(--parcels-row-background, var(--secondary-background-color, #f2f2f2));
  }
  :host([appearance="plain"]) ha-card .chip.returned {
    background: transparent;
  }
  :host([appearance="plain"]) ha-card .chip.return.done {
    background: color-mix(
      in srgb,
      var(--parcels-row-background, var(--secondary-background-color, #f2f2f2)) 50%,
      transparent
    );
  }
  :host([appearance="plain"]) ha-card .chip-main {
    min-height: 48px;
    padding: 8px 12px;
  }
  :host([appearance="plain"]) ha-card .chip-row {
    gap: 10px;
  }
  :host([appearance="plain"]) ha-card button.chip-main:hover {
    background: color-mix(in srgb, var(--primary-text-color, #212121) 6%, transparent);
  }
  :host([appearance="plain"]) ha-card button.chip-main:focus-visible {
    outline: 2px solid var(--parcels-accent, var(--primary-color, #03a9f4));
    outline-offset: -2px;
  }
  :host([appearance="plain"]) ha-card .merge-note {
    padding: 0 12px 8px;
  }
  :host([appearance="plain"]) ha-card .link-btn,
  :host([appearance="plain"]) ha-card a {
    color: var(--parcels-accent, var(--primary-color, #03a9f4));
  }
  :host([appearance="plain"]) ha-card :is(button, a, input, select, textarea, [tabindex]):focus-visible {
    outline-color: var(--parcels-accent, var(--primary-color, #03a9f4));
  }
  :host([appearance="plain"]) ha-card .chip.return .ret-icon {
    --mdc-icon-size: 24px;
  }
  .status-icon {
    flex: none;
    color: var(--chip-color);
    --mdc-icon-size: 24px;
  }
  /* On a light fill, the status colours alone are too faint: mixed with the text colour, they keep 3:1. */
  :host([appearance="plain"]:not([dark])) .status-icon {
    color: color-mix(in srgb, var(--chip-color) 60%, var(--primary-text-color, #212121));
  }
`,Q=R`
  dialog {
    /* The screen edges the device keeps for itself (status bar, notch, home
       indicator): Home Assistant's values, which its apps set, else the browser's. */
    --parcels-inset-top: var(--safe-area-inset-top, env(safe-area-inset-top, 0px));
    --parcels-inset-right: var(--safe-area-inset-right, env(safe-area-inset-right, 0px));
    --parcels-inset-bottom: var(--safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
    --parcels-inset-left: var(--safe-area-inset-left, env(safe-area-inset-left, 0px));
    box-sizing: border-box;
    width: min(560px, calc(100vw - 32px - var(--parcels-inset-left) - var(--parcels-inset-right)));
    max-width: none;
    max-height: calc(100vh - 32px - var(--parcels-inset-top) - var(--parcels-inset-bottom));
    max-height: calc(100dvh - 32px - var(--parcels-inset-top) - var(--parcels-inset-bottom));
    padding: 0;
    border: none;
    border-radius: 16px;
    background: var(--ha-dialog-surface-background, var(--mdc-theme-surface, var(--card-background-color, #fff)));
    color: var(--primary-text-color, #212121);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  }
  dialog[open] {
    display: flex;
    flex-direction: column;
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.45);
  }
  .dialog-header {
    display: flex;
    flex: none;
    align-items: flex-start;
    gap: 8px;
    padding: 16px 12px 8px 24px;
  }
  .dialog-heading {
    flex: 1 1 auto;
    min-width: 0;
  }
  .dialog-title {
    margin: 6px 0 0;
    font-size: 1.25rem;
    font-weight: 500;
    line-height: 1.3;
    overflow-wrap: anywhere;
  }
  .dialog-badges {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-top: 6px;
  }
  .dialog-content {
    flex: 1 1 auto;
    min-height: 0;
    padding: 0 24px 16px;
    overflow: auto;
    overscroll-behavior: contain;
  }
  .dialog-actions {
    display: flex;
    flex: none;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 8px;
    padding: 12px 24px 20px;
    border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
  }
  .dialog-actions .spacer {
    flex: 1 1 auto;
  }
  .dialog-error,
  .dialog-status {
    flex: none;
    padding: 0 24px;
  }
  .dialog-error .alert,
  .dialog-status .alert {
    margin: 0 0 12px;
  }
  .section-title {
    margin: 16px 0 8px;
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--secondary-text-color, #727272);
  }
  /* Full screen on phones, held clear of the edges the device keeps, so that the
     header with the close button and the actions can always be reached. */
  @media (max-width: 600px), (max-height: 500px) {
    dialog {
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      max-height: none;
      margin: 0;
      padding-top: var(--parcels-inset-top);
      padding-right: var(--parcels-inset-right);
      padding-bottom: var(--parcels-inset-bottom);
      padding-left: var(--parcels-inset-left);
      border-radius: 0;
    }
    .dialog-header {
      padding-left: 16px;
    }
    .dialog-content {
      padding: 0 16px 16px;
    }
    .dialog-actions {
      padding: 12px 16px 16px;
    }
    .dialog-error,
    .dialog-status {
      padding: 0 16px;
    }
  }
`;var Ds={tracking_number:"",carrier:"",merchant:"",private:!1},kn=class extends q{static properties={_form:{state:!0},_missingNumber:{state:!0},_notice:{state:!0}};static styles=[N,Q,R`
      form {
        display: flex;
        flex-direction: column;
        gap: 12px;
        padding-top: 8px;
      }
      #tracking-number {
        font-family: var(--code-font-family, monospace);
      }
      .field-error {
        margin: 0;
        font-size: 0.8125rem;
        color: var(--error-color, #db4437);
      }
    `];constructor(){super(),this._form=Ds,this._missingNumber=!1,this._notice=null}async open(e=null){this._form=Ds,this._missingNumber=!1,this._notice=null,await this.showDialog(e)}canLightDismiss(){return!1}renderContent(){let e=this._form,r=this._missingNumber;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.addTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <form id="add-form" novalidate @submit=${this._submit}>
          <label class="field">
            <span class="field-label">${i.fieldTrackingNumber}</span>
            <input
              id="tracking-number"
              name="tracking_number"
              required
              autocomplete="off"
              autocapitalize="characters"
              spellcheck="false"
              data-autofocus
              .value=${j(e.tracking_number)}
              aria-invalid=${r?"true":"false"}
              aria-describedby=${r?"tracking-error":c}
              @input=${this._onInput}
            />
          </label>
          ${r?l`<p class="field-error" id="tracking-error">${i.trackingRequired}</p>`:c}
          <label class="field">
            <span class="field-label">${i.fieldCarrier}</span>
            <select name="carrier" @change=${this._onInput}>
              <option value="" ?selected=${e.carrier===""}>${i.carrierAuto}</option>
              ${or().map(n=>l`<option value=${n.id} ?selected=${e.carrier===n.id}>
                    ${n.name}
                  </option>`)}
            </select>
          </label>
          <label class="field">
            <span class="field-label">${i.fieldMerchant}</span>
            <input
              name="merchant"
              autocomplete="off"
              .value=${j(e.merchant)}
              @input=${this._onInput}
            />
          </label>
          <label class="check-row">
            <input
              type="checkbox"
              name="private"
              .checked=${j(e.private)}
              @change=${this._onInput}
            />
            <span>${i.fieldPrivate}</span>
          </label>
        </form>
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      <div class="dialog-status" role="status">
        ${this._notice?l`<div class="alert" data-add-notice>
              <ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._notice}</span>
            </div>`:c}
      </div>
      <div class="dialog-actions">
        ${this._notice?l`<button type="button" class="btn primary" data-add-done @click=${this.closeDialog}>
              ${i.close}
            </button>`:l`<button type="button" class="btn" @click=${this.closeDialog}>${i.cancel}</button>
              <button
                type="submit"
                form="add-form"
                class="btn primary"
                aria-disabled=${this._busy?"true":"false"}
              >
                ${i.addSubmit}
              </button>`}
      </div>
    `}_onInput(e){let r=e.currentTarget,n=r.name,s=r instanceof HTMLInputElement&&r.type==="checkbox"?r.checked:r.value;this._form={...this._form,[n]:s},this._notice=null,n==="tracking_number"&&this._missingNumber&&r.value.trim()&&(this._missingNumber=!1)}_submit(e){e.preventDefault();let r=this.hass;if(!r||this._busy)return;let n=Is(this._form);if(!n){this._missingNumber=!0,this.focusAfterRender("#tracking-number");return}let s=!1;this.runAction(async()=>{s=(await gn(r,"add",n))?.already_tracked===!0},()=>{s?this._notice=i.addAlreadyTracked:this.closeDialog()})}};O("parcels-add-dialog",kn);function mr(t){let e=new Blob([t.content],{type:`${t.mime};charset=utf-8`}),r=URL.createObjectURL(e),n=document.createElement("a");n.href=r,n.download=t.filename,n.style.display="none",document.body.append(n),n.click(),n.remove(),setTimeout(()=>URL.revokeObjectURL(r),1e4)}function Fs(){return globalThis.isSecureContext!==!1&&typeof navigator<"u"&&typeof navigator.clipboard?.writeText=="function"}function fr(t){if(typeof navigator>"u"||typeof navigator.canShare!="function")return null;let e=new File([t.content],t.filename,{type:t.mime});try{return navigator.canShare({files:[e]})?e:null}catch{return null}}var pd=/^parcels-\d{4}-\d{2}-\d{2}\.(?:csv|json)$/;function hd(t=md()){try{return new Intl.NumberFormat(t[0]).formatToParts(1.5).find(r=>r.type==="decimal")?.value===","?";":","}catch{return","}}function md(){return typeof navigator>"u"?[]:navigator.languages?.length?navigator.languages:[navigator.language]}function fd(t,e){if(typeof t!="object"||t===null)return null;let r=t;return typeof r.content!="string"||typeof r.count!="number"?null:{filename:typeof r.filename=="string"&&pd.test(r.filename)?r.filename:`parcels.${e}`,mime:e==="csv"?"text/csv":"application/json",content:r.content,count:r.count}}var xn=class extends q{static properties={_format:{state:!0},_separator:{state:!0},_archived:{state:!0},_file:{state:!0},_shareable:{state:!0},_outcome:{state:!0},_asText:{state:!0}};static styles=[N,Q,R`
      .export-text {
        box-sizing: border-box;
        width: 100%;
        margin-top: 4px;
        font-family: var(--code-font-family, monospace);
        font-size: 0.8125rem;
        white-space: pre;
        user-select: text;
        -webkit-user-select: text;
      }
      .dialog-content > p {
        margin: 0 0 12px;
      }
      fieldset {
        margin: 0 0 12px;
        padding: 0;
        border: 0;
      }
      legend {
        margin-bottom: 4px;
        padding: 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .check-row input[type="radio"] {
        flex: none;
        width: 18px;
        height: 18px;
        min-height: 0;
        margin: 0;
        padding: 0;
        accent-color: var(--primary-color, #03a9f4);
      }
      fieldset .hint {
        margin-top: 2px;
      }
      .outcome:empty {
        display: none;
      }
    `];_request=0;constructor(){super(),this._format="csv",this._separator=hd(),this._archived=!0,this._file=null,this._shareable=null,this._outcome="idle",this._asText=!1}async open(e=null){this._file=null,this._shareable=null,this._outcome="idle",await this.showDialog(e),await this._load()}dialogClosed(){this._file=null,this._shareable=null,this._outcome="idle",this._asText=!1,this._request+=1}async _load(){let e=this.hass;if(!e||!this.isOpen)return;this._request+=1;let r=this._request,n=this._format;this._file=null,this._shareable=null,this._outcome="idle",this._error=null;try{let s=await L(e,"export",{format:n,separator:this._separator,archived:this._archived});if(r!==this._request||!this.isOpen)return;let a=fd(s,n);this._file=a,this._shareable=a?fr(a):null,a===null&&(this._error=i.exportFailed)}catch(s){r===this._request&&this.isOpen&&(this._error=p(i.actionFailed,{message:B(s)}))}}_choose(e){e(),this._load()}renderContent(){let e=this._file,r=this._shareable!==null,n=Fs(),s=e!==null;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.exportTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p class="hint">${i.exportIntro}</p>
        <fieldset>
          <legend>${i.exportFormat}</legend>
          ${this._radio("format","csv",i.exportCsv,this._format==="csv",()=>{this._format="csv"})}
          ${this._radio("format","json",i.exportJson,this._format==="json",()=>{this._format="json"})}
        </fieldset>
        ${this._format==="csv"?l`<fieldset aria-describedby="export-separator-hint">
              <legend>${i.exportSeparator}</legend>
              ${this._radio("separator",",",i.exportComma,this._separator===",",()=>{this._separator=","})}
              ${this._radio("separator",";",i.exportSemicolon,this._separator===";",()=>{this._separator=";"})}
              <p class="hint" id="export-separator-hint">${i.exportSeparatorHint}</p>
            </fieldset>`:c}
        <label class="check-row">
          <input
            type="checkbox"
            data-archived
            .checked=${this._archived}
            @change=${a=>this._choose(()=>{this._archived=a.currentTarget.checked})}
          />
          <span>${i.exportArchived}</span>
        </label>
        <p class="hint" role="status" data-ready>${this._readyText(e)}</p>
        <p class="hint outcome" role="status" data-outcome>${this._outcomeText(e)}</p>
        ${this._asText&&e&&!n?l`<label class="field-label" for="export-text">${i.exportTextLabel}</label>
              <textarea
                id="export-text"
                class="export-text"
                readonly
                rows="8"
                data-text
                @focus=${a=>a.currentTarget.select()}
                .value=${e.content.replace(/^\uFEFF/,"")}
              ></textarea>`:c}
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${i.close}</button>
        <span class="spacer"></span>
        ${r?l`<button
              type="button"
              class="btn"
              data-share
              aria-disabled=${s?"false":"true"}
              @click=${this._share}
            >
              <ha-icon icon="mdi:share-variant" aria-hidden="true"></ha-icon>${i.exportShare}
            </button>`:c}
        ${n?l`<button
              type="button"
              class="btn"
              data-copy
              aria-disabled=${s?"false":"true"}
              @click=${this._copy}
            >
              <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.exportCopy}
            </button>`:l`<button
              type="button"
              class="btn"
              data-show-text
              aria-expanded=${this._asText?"true":"false"}
              aria-disabled=${s?"false":"true"}
              @click=${()=>{this._file&&(this._asText=!this._asText)}}
            >
              <ha-icon icon="mdi:text-box-outline" aria-hidden="true"></ha-icon>${i.exportShowText}
            </button>`}
        <button
          type="button"
          class="btn primary"
          data-download
          data-autofocus
          aria-disabled=${s?"false":"true"}
          @click=${this._download}
        >
          <ha-icon icon="mdi:download" aria-hidden="true"></ha-icon>${i.exportDownload}
        </button>
      </div>
    `}_radio(e,r,n,s,a){return l`<label class="check-row">
      <input
        type="radio"
        name=${e}
        value=${r}
        data-choice=${`${e}:${r}`}
        .checked=${s}
        @change=${()=>this._choose(a)}
      />
      <span>${n}</span>
    </label>`}_readyText(e){return e===null?this._error?"":i.exportPreparing:e.count===1?i.exportReadyOne:p(i.exportReady,{count:e.count})}_outcomeText(e){switch(this._outcome){case"downloaded":return p(i.exportDownloaded,{filename:e?.filename??""});case"shared":return i.exportShared;case"copied":return i.exportCopied;case"copy-failed":return i.exportCopyFailed;case"share-failed":return i.exportShareFailed;default:return""}}_download(){let e=this._file;e&&(mr(e),this._outcome="downloaded")}async _share(){let e=this._file,r=this._shareable;if(!(!e||!r)){this._outcome="idle";try{await navigator.share({files:[r],title:e.filename}),this._outcome="shared"}catch(n){n instanceof DOMException&&n.name==="AbortError"||(this._outcome="share-failed")}}}async _copy(){let e=this._file;if(e){this._outcome="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(e.content.replace(/^\uFEFF/,"")),this._outcome="copied"}catch{this._outcome="copy-failed"}}}};O("parcels-export-dialog",xn);function $n(t){return typeof t=="string"&&t!==""?t:null}function gd(t){let e=typeof t=="object"&&t!==null?t:{},r=$n(e.path),n=e.item_names===!0;return r?{path:r,url:$n(e.url),created:$n(e.created),item_names:n}:{path:null,url:null,created:null,item_names:n}}function _d(t,e){return t.path?t.url??`${e.replace(/\/+$/,"")}${t.path}`:null}var Sn=class extends q{static properties={_feed:{state:!0},_asking:{state:!0},_copyState:{state:!0},_status:{state:!0}};static styles=[N,Q,R`
      .dialog-content > p {
        margin: 0 0 12px;
      }
      .dialog-content > .hint {
        margin-bottom: 12px;
      }
      .link-label {
        display: block;
        margin-bottom: 4px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 12px;
      }
      .copy-row input {
        flex: 1 1 100%;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty,
      .done:empty {
        display: none;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .how {
        margin: 0 0 12px;
        padding-inline-start: 20px;
        font-size: 0.875rem;
      }
      .how li + li {
        margin-top: 4px;
      }
    `];constructor(){super(),this._feed=null,this._asking=null,this._copyState="idle",this._status=""}async open(e=null){this._reset(),await this.showDialog(e),await this._command("calendar_feed","[data-autofocus]")}dialogClosed(){this._reset()}_reset(){this._feed=null,this._asking=null,this._copyState="idle",this._status=""}_command(e,r,n=""){let s=this.hass;if(!s)return Promise.resolve();let a=null;return this.runAction(async()=>{a=await L(s,e)},()=>{this._feed=gd(a),this._asking=null,this._copyState="idle",this._status=n,this.focusAfterRender(r)})}renderContent(){let e=this._feed;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.feedTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p>${i.feedIntro}</p>
        <p class="hint">${i.feedWhat}</p>
        ${e?this._renderItemNames(e):c}
        ${e===null?this._error?c:l`<p class="hint" role="status">${i.feedLoading}</p>`:e.path?this._renderLink(e):l`<p class="hint">${i.feedPrivacy}</p>`}
        <p class="hint done" role="status">${this._status}</p>
      </div>
      ${this._error?l`<div class="dialog-error">
              <div class="alert error" role="alert">
                <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
                <span class="grow">${this._error}</span>
              </div>
            </div>`:c}
      ${this._asking?this._renderAsking(this._asking):c}
      <div class="dialog-actions">${this._renderActions(e)}</div>
    `}_renderItemNames(e){return e.item_names?l`<div class="alert" data-item-names>
          <ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${i.feedItemsOn}</span>
        </div>`:l`<p class="hint" data-item-names>${i.feedItemsOff}</p>`}_renderLink(e){let r=typeof location>"u"?"":location.origin,n=_d(e,r)??"";return l`
      <label class="field-label link-label" for="feed-link">${i.feedLink}</label>
      <div class="copy-row">
        <input
          id="feed-link"
          readonly
          spellcheck="false"
          .value=${n}
          @focus=${s=>s.currentTarget.select()}
        />
        <button type="button" class="btn primary" data-copy data-autofocus @click=${this._copy}>
          <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.feedCopy}
        </button>
        <span class="copy-status hint" role="status">
          ${this._copyState==="copied"?i.feedCopied:this._copyState==="failed"?i.feedCopyFailed:""}
        </span>
      </div>
      ${e.url?c:l`<div class="alert warning">
              <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${i.feedNoUrl}</span>
            </div>`}
      <p class="hint">${i.feedPrivacy}</p>
      <h3 class="section-title">${i.feedHowTitle}</h3>
      <ul class="how">
        <li>${i.feedHowApple}</li>
        <li>${i.feedHowGoogle}</li>
        <li>${i.feedHowOutlook}</li>
      </ul>
      <p class="hint">${i.feedReach}</p>
    `}_renderAsking(e){let r=e==="reset";return l`<div class="dialog-status">
      <div class="alert warning" role="group" aria-labelledby="feed-ask">
        <span class="grow" id="feed-ask"
          >${r?i.feedResetAsk:i.feedDeleteAsk}</span
        >
        <button type="button" class="btn" data-ask-cancel @click=${this._cancelAsking}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class=${r?"btn primary":"btn danger primary"}
          data-ask-confirm
          aria-disabled=${this._busy?"true":"false"}
          @click=${r?this._resetLink:this._deleteLink}
        >
          ${r?i.feedReset:i.feedDelete}
        </button>
      </div>
    </div>`}_renderActions(e){let r=this._busy?"true":"false";return e?.path?l`<button
          type="button"
          class="btn danger"
          data-ask="delete"
          aria-disabled=${r}
          @click=${()=>this._ask("delete")}
        >
          ${i.feedDelete}
        </button>
        <button
          type="button"
          class="btn"
          data-ask="reset"
          aria-disabled=${r}
          @click=${()=>this._ask("reset")}
        >
          ${i.feedReset}
        </button>
        <span class="spacer"></span>
        <button type="button" class="btn" @click=${this.closeDialog}>${i.close}</button>`:l`<button type="button" class="btn" @click=${this.closeDialog}>
        ${i.close}
      </button>
      ${e?l`<button
              type="button"
              class="btn primary"
              data-create
              data-autofocus
              aria-disabled=${r}
              @click=${this._createLink}
            >
              ${i.feedCreate}
            </button>`:c}`}_ask(e){this._busy||(this._asking=e,this._status="",this.focusAfterRender("[data-ask-cancel]"))}handleEscape(){return this._asking===null?!1:(this._cancelAsking(),!0)}_cancelAsking(){let e=this._asking;this._asking=null,e&&this.focusAfterRender(`[data-ask="${e}"]`)}_createLink(){this._command("calendar_feed/create","[data-copy]")}_resetLink(){this._command("calendar_feed/reset","[data-copy]",i.feedResetDone)}_deleteLink(){this._command("calendar_feed/delete","[data-create]",i.feedDeleteDone)}async _copy(e){let r=e.currentTarget,n=this.renderRoot.querySelector("#feed-link"),s=n?.value;if(!s)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(s),this._copyState="copied";return}catch{}n.focus(),n.select();let a=!1;try{a=document.execCommand("copy")}catch{a=!1}this._copyState=a?"copied":"failed",a&&r.focus()}};O("parcels-feed-dialog",Sn);function bd(t){try{return Intl.DateTimeFormat.supportedLocalesOf([t]),t}catch{return"en"}}function yd(){let t=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return t==="h11"||t==="h12"}function pe(t,e){let r=bd(t?.locale?.language||t?.language||"en"),n=t?.locale?.time_format,s;n==="12"?s=!0:n==="24"?s=!1:n==="system"&&(s=yd());let a=t?.locale?.time_zone==="local"?void 0:e||t?.config?.time_zone||void 0;return{language:r,hour12:s,timeZone:a}}var Hs=new Map;function ue(t,e,r){let n=e.hour!==void 0||e.timeStyle!==void 0,s={...e,timeZone:r?"UTC":t.timeZone};n&&t.hour12!==void 0&&(s.hour12=t.hour12);let a=JSON.stringify([t.language,s]),o=Hs.get(a);if(!o){try{o=new Intl.DateTimeFormat(t.language,s)}catch{o=new Intl.DateTimeFormat(t.language,{...s,timeZone:void 0})}Hs.set(a,o)}return o}function _r(t){let e=ur(t);return e?new Date(Date.UTC(e.year,e.month-1,e.day)):null}var br={weekday:"short",day:"numeric",month:"short"},Us={day:"numeric",month:"short",year:"numeric"},Re={dateStyle:"medium"};function $(t,e,r=br){let n=_r(t);return n?ue(e,r,!0).format(n):t}var vd={weekday:"short",day:"numeric"},wd=/^en(?:-|$)/;function Bs(t,e){let r=_r(t);if(!r)return t;let n=ue(e,vd,!0);if(wd.test(n.resolvedOptions().locale)){let s=n.formatToParts(r),a=s.find(d=>d.type==="weekday")?.value,o=s.find(d=>d.type==="day")?.value;if(a&&o)return`${a} ${o}`}return n.format(r)}function M(t,e,r,n=br){let s=_r(t),a=_r(e);return!s||!a?[t,e].filter(Boolean).join(" \u2013 "):t===e?ue(r,n,!0).format(s):ue(r,n,!0).formatRange(s,a)}function gr(t,e){let r=/^(\d{1,2}):(\d{2})/.exec(t);if(!r)return t;let n=new Date(Date.UTC(1970,0,1,Number(r[1]),Number(r[2])));return ue(e,{hour:"numeric",minute:"2-digit"},!0).format(n)}function K(t,e,r){return t&&e?`${gr(t,r)}\u2013${gr(e,r)}`:t?p(i.windowFrom,{time:gr(t,r)}):e?p(i.windowUntil,{time:gr(e,r)}):null}function I(t,e){if(!t)return"";let r=z(t);return r===null?t:ue(e,{dateStyle:"medium",timeStyle:"short"},!1).format(r)}function zs(t,e,r){let n=z(t),s=z(e);return n===null||s===null||n===s?I(n===null?e:t,r):ue(r,{dateStyle:"medium",timeStyle:"short"},!1).formatRange(Math.min(n,s),Math.max(n,s))}var kd={year:"numeric",month:"2-digit",day:"2-digit"};function Ws(t,e){let r=z(t);return r===null?"":ue(e,kd,!1).format(r)}var xd={hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"};function $d(t,e){return t%1e3!==0?!1:ue({language:"en-GB",hour12:void 0,timeZone:e},xd,!1).formatToParts(t).every(n=>n.type==="literal"||n.value==="00")}function _e(t,e){let r=t?z(t):null;if(r===null)return"";let n=ue(e,br,!1).format(r);return $d(r,e.timeZone)?n:p(i.dayAtTime,{day:n,time:ue(e,{timeStyle:"short"},!1).format(r)})}function le(t,e,r=br){let n=t?z(t):null;return n===null?"":p(i.dayTimeNotKnown,{day:ue(e,r,!1).format(n)})}var yr="var(--secondary-text-color, #727272)",js="var(--info-color, #039be5)",Sd="var(--warning-color, #ffa600)",Td="var(--success-color, #43a047)",qs="var(--error-color, #db4437)",Rd="var(--purple-color, #926bc7)",Ks={ordered:yr,shipped:js,in_transit:js,out_for_delivery:Sd,delivered:Td,attempted:qs,exception:qs,ready_for_pickup:Rd,returned:yr,cancelled:yr},Gs={ordered:"mdi:cart-outline",shipped:"mdi:truck-fast",in_transit:"mdi:truck-fast",out_for_delivery:"mdi:truck-delivery",delivered:"mdi:package-check",ready_for_pickup:"mdi:storefront",attempted:"mdi:alert-circle-outline",exception:"mdi:alert-circle-outline"};function be(t){return t.status==="attempted"&&t.waiting===!0}function Nt(t){return be(t)?"ready_for_pickup":t.status}function Ys(t){return(Object.hasOwn(Gs,t)?Gs[t]:void 0)??"mdi:package-variant-closed"}function mt(t){return Object.hasOwn(Ks,t)?Ks[t]:yr}var Vs={ordered:0,shipped:1,in_transit:2,exception:2,attempted:3,out_for_delivery:3,ready_for_pickup:3,delivered:4,returned:4,cancelled:4};function It(t){return Object.hasOwn(Vs,t)?Vs[t]:0}var Pd=new Set(["delivered","returned","cancelled"]);function at(t){return!Pd.has(t)}function Be(t){if(typeof t!="string")return null;let e=t.trim();return e||null}function ot(t){let e=t.trim();if(!/^[a-z0-9]+(?:[_-][a-z0-9]+)*$/.test(e))return e;let r=e.replace(/[_-]+/g," ");return r.charAt(0).toUpperCase()+r.slice(1)}function lt(t,e){let r=Be(e);return r?Object.hasOwn(t,r)?t[r]??r:ot(r):""}function T(t){let e=Be(t.carrier_name);if(e)return e;let r=Be(t.carrier);return!r||r==="other"?null:Object.hasOwn(Ce,r)?cs(r):ot(r)}function x(t){return t.restricted?i.privateParcel:Be(t.merchant)??Be(t.name)??T(t)??Be(t.tracking_number)??i.unnamedParcel}function Qs(t){let e=Be(t.name),r=(t.carried_orders??0)>1;return e&&!r&&!t.restricted&&e!==x(t)?e:null}function Zs(t){return t.eta_source==="parcelapp"?We(t.eta_source):null}function de(t){return lt(us,t)}function ye(t){return t.status==="exception"&&t.customs!==null}function Dt(t){return t?.settled?t.nothing_due?i.customsNothingDue:i.customsPaid:null}function Js(t){return ye(t)&&t.customs?.settled&&t.customs.nothing_due?i.customsNothingDueShort:te(t)}function Tn(t){let e=(t??"").replace(/\s+/g," ").split(",")[0]?.trim();return e||null}function te(t){if(be(t)){let e=Tn(t.pickup_point);return e?p(i.waitingForPickupAt,{point:e}):i.waitingForPickup}if(ye(t)){let e=Dt(t.customs);return e||(t.customs?.payment?i.payCustoms:i.customsHeld)}return de(t.status)}function ze(t){return lt(lr,t)}function We(t){return lt(hs,t)}function Xs(t){return lt(ms,t)}function ea(t){switch(t.inferred_reason){case"quiet":return i.inferredQuietNotice;case"return":return i.inferredReturnNotice;case"shipment":return i.inferredShipmentNotice;default:return i.inferredNotice}}function Ft(t){return lt(fs,t)}function Rn(t,e){let r=Be(e);return r&&Object.hasOwn(t,r)?t[r]??null:null}function vr(t){return Rn(_s,t)}function wr(t){return Rn(gs,t)}function kr(t){return Rn(ps,t)}function Pn(t,e){let r=t?.states?.[e]?.attributes?.friendly_name;return typeof r=="string"&&r.trim()?r.trim():null}function En(t){return lt(yn,t)}function ta(t,e){return t==="same_merchant_day"||t==="box_more"?lt(yn,e.status==="delivered"?"same_merchant_day":"box_more"):En(t)}var se={weekday:"short",day:"numeric",month:"short",year:"numeric"};function An(t,e){let r=t.available_from;return r&&e&&r>e&&be(t)?r:null}function Ed(t,e,r){let n=An(t,e);return n?n===ie(e,1)?i.fromTomorrow:p(i.fromDate,{date:$(n,r,se)}):null}function ra(t,e,r=""){let n=Ed(t,r,e),s=be(t)?[te(t),i.afterMissedDelivery,...n?[n]:[]].join(" \xB7 "):te(t),a=ye(t)&&t.customs?.settled?t.customs.settled_at:null;if(a)return`${s} \xB7 ${p(i.sinceDate,{date:I(a,e)})}`;let o=t.status==="attempted"&&t.status_reported?i.reportedDate:i.sinceDate;if(t.status_undated){let d=t.status_timeless?le(t.status_time,e,Re):"";return`${s} \xB7 ${d?p(o,{date:d}):i.dateNotKnownInline}`}return t.status_time?`${s} \xB7 ${p(o,{date:I(t.status_time,e)})}`:s}function na(t,e){let r;if(t.delivered_undated)r=t.delivered_timeless&&le(t.delivered_at,e,Re)||i.dateNotKnown;else if(t.delivered_at)r=I(t.delivered_at,e);else return null;let n=kr(t.left_at);return n?`${r} \xB7 ${n}`:r}function ia(t,e,r){let n=t.next_attempt;return n&&n>=e?$(n,r,se):null}function Cn(t,e){return t.collect_by?$(t.collect_by,e,se):null}var sa=["doorbell","camera","sensor"],aa=["neighbour","mailbox","door","reception","garage","locker"],xr=["window_missed","late","stuck","delayed"];function Mn(t,e){let r=[],n=new Map;for(let s of t){let a=e(s),o=a===null?void 0:n.get(a);if(o){o.push(s);continue}let d=[s];r.push(d),a!==null&&n.set(a,d)}return r}function Ln(t,...e){return t.restricted||t.shipment_group===null?null:JSON.stringify([t.shipment_group,t.status,...e])}function Pe(t,e){return t.id<e.id?-1:t.id>e.id?1:0}function ft(t){return Mn(t,e=>Ln(e)).map(e=>{let r=[...e].sort(Pe);return{parcel:e.reduce((n,s)=>Pe(s,n)<0?s:n),members:r}})}function Ad(t){return t.reduce((e,r)=>r!==null&&(e===null||r<e)?r:e,null)}function Cd(t){return t.reduce((e,r)=>r!==null&&(e===null||r>e)?r:e,null)}function Md(t){let e=s=>xr.indexOf(s.reason),r=new Set,n=[];for(let s of t.flatMap(a=>a.attention).sort((a,o)=>e(a)-e(o)))r.has(s.reason)||(r.add(s.reason),n.push(s));return n}function $r(t,e){return e.length<2?t:{...t,window_start:Ad(e.map(r=>r.window_start)),window_end:Cd(e.map(r=>r.window_end)),ai:e.some(r=>r.ai),ai_filled:e.some(r=>r.ai_filled),private:e.some(r=>r.private),has_code:e.some(r=>r.has_code),pickup_code:Ld(e),items:Od(t,e),auto_merged:e.find(r=>r.auto_merged)?.auto_merged??null,hand_merged:e.find(r=>r.hand_merged)?.hand_merged??null,inferred:e.some(r=>r.inferred),awaiting_number:e.some(r=>r.awaiting_number),attention:Md(e)}}function Ld(t){let e=new Set;for(let r of t){let n=r.pickup_code?.trim();n&&e.add(n)}return e.size>0?[...e].join(", "):null}function Od(t,e){let r=[...t.items],n=new Set(r);for(let s of e)for(let a of s.items)n.has(a)||(n.add(a),r.push(a));return r}function oa(t,e){let r=e.shipment_group;if(r===null||e.restricted)return[];let n=t.filter(s=>s.shipment_group===r&&!s.restricted).sort((s,a)=>(s.tracking_number??"").localeCompare(a.tracking_number??"","en",{numeric:!0})||Pe(s,a));return n.length>1?n:[]}function D(t){let e=ne(t.eta_start)?t.eta_start:null,r=ne(t.eta_end)?t.eta_end:null,n=e??r;return n?{start:n,end:r&&k(r,n)>=0?r:n}:null}function re(t){return at(t.status)}function gt(t){return t.status==="ready_for_pickup"||t.waiting}function Tr(t,e){let r=z(t.status_time),n=z(e.status_time);return r!==n?r===null?1:n===null?-1:n-r:t.id<e.id?-1:t.id>e.id?1:0}function Nd(t){return(t.status==="attempted"||t.status==="exception")&&z(t.status_time)!==null}function pa(t){return t.filter(e=>re(e)&&!e.archived&&D(e)===null&&!Nd(e)).sort(Tr)}var Id=7,Dd=9999;function la(t){return t.replace(/[^0-9a-z]/gi,"").toUpperCase()}function da(t){return t.merchant?.trim().toLowerCase()??""}function Sr(t,e){let r=t.delivered_undated&&!t.delivered_timeless;return t.status!=="delivered"||t.inferred||r?null:P(t.delivered_at,e)}function ca(t,e){let r=Sr(t,e);if(r)return{start:r,end:r};let n=D(t);if(n)return n;let s=P(t.delivered_at??t.status_time,e);return s?{start:s,end:s}:null}function Ht(t,e){return t.private!==e.private}function ha(t,e,r){let n=(s,a)=>{let o=Sr(s,r),d=P(a.shipped_at??a.ordered_at,r);return o!==null&&d!==null&&k(o,d)<0};return n(t,e)||n(e,t)}function On(t,e,r){let n=ca(t,r),s=ca(e,r);return!n||!s?Dd:k(n.end,s.start)<0?ee(n.end,s.start):k(s.end,n.start)<0?ee(s.end,n.start):0}function Nn(t,{timeZone:e}){let r=new Set(t.order_numbers.map(la).filter(Boolean)),n=da(t),s=a=>a.order_numbers.some(o=>r.has(la(o)))?0:n&&da(a)===n?1:2;return(a,o)=>s(a)-s(o)||+!re(a)-+!re(o)||On(t,a,e)-On(t,o,e)||Tr(a,o)}function Fd(t,{today:e,timeZone:r}){if(t.archived||t.status==="cancelled")return!0;if(re(t))return!1;let n=P(t.delivered_at??t.status_time,r);return n!==null&&ee(n,e)>Id}function ua(t){return(t??"").replace(/[^0-9a-z]/gi,"").toUpperCase()}function Rr(t,e,r){let n=ua(t.tracking_number),s=ua(e.tracking_number);if(n&&s&&n!==s)return!0;let a=[_n(t.carrier),_n(e.carrier)];if((n||s)&&a[0]&&a[1]&&a[0]!==a[1])return!0;let o=[Sr(t,r),Sr(e,r)];return o[0]!==null&&o[1]!==null&&o[0]!==o[1]}function ma(t,e,r,n=new Set){let s=[],a=[];for(let u of t){if(u.id===e.id||u.restricted)continue;(Fd(u,r)||ha(e,u,r.timeZone)?a:s).push(u)}s.sort(Nn(e,r)),a.sort(Tr);let o=u=>n.has(u.id)?2:Rr(e,u,r.timeZone)?1:0,d=(u,h)=>o(u)-o(h);return{likely:s.sort(d),older:a.sort(d)}}function fa(t,e,r){return e.has(t)?"ruled_out":r.has(t)?"elsewhere":null}function ga(t,e){let r=e.toLowerCase().split(/\s+/).filter(Boolean);return r.length?t.filter(n=>{let s=[n.merchant,T(n),n.tracking_number,...n.order_numbers,...n.items].filter(Boolean).join(" ").toLowerCase();return r.every(a=>s.includes(a))}):[...t]}function _a(t){let e=new Map;for(let r of t??[]){let n=e.get(r.parcel.id)??[];for(let s of r.candidates)n.some(a=>a.id===s.id)||n.push(s);e.set(r.parcel.id,n)}return e}function In(t,e){let r=[],n=new Set,s=(a,o,d)=>{n.has(o.id)||(n.add(o.id),r.push({suggestionId:a.id,parcel:o,candidateId:d,reason:a.reason}))};for(let a of t??[])if(a.parcel.id===e)for(let o of a.candidates)s(a,o,o.id);else a.candidates.some(o=>o.id===e)&&s(a,a.parcel,e);return r}function ba(t,e,{timeZone:r}){let n=s=>On(t,s.parcel,r);return e.filter(s=>!ha(t,s.parcel,r)).sort((s,a)=>n(s)-n(a)||Tr(s.parcel,a.parcel))}function ya(t,e,r){return In(t,e).map(n=>n.parcel).filter(n=>n.id!==r&&!n.archived&&!n.restricted&&n.status!=="cancelled"&&n.status!=="returned"&&(n.items.length>0||n.order_numbers.length>0))}function Hd(t){let e=t.length>1,r=t.some(n=>n.candidateId===n.parcel.id);return t.length&&t.every(n=>n.reason==="same_reference")?r?i.possibleHintShipment:e?i.possibleHintStemMany:i.possibleHintStemOne:t.length&&t.every(n=>n.reason==="amazon_tracking")?r?e?i.possibleHintAmazonDeliveryMany:i.possibleHintAmazonDeliveryOne:e?i.possibleHintAmazonMany:i.possibleHintAmazonOne:t.length&&t.every(n=>n.reason==="same_order")?e?i.possibleHintSameOrderMany:i.possibleHintSameOrderOne:t.length&&t.every(n=>n.reason==="same_merchant")?r?e?i.possibleHintShopPackageMany:i.possibleHintShopPackageOne:e?i.possibleHintShopMany:i.possibleHintShopOne:t.length&&t.every(n=>n.reason==="box_more")?r?i.possibleHintBoxMore:i.possibleHintBoxMoreOrder:r?e?i.possibleHintDeliveryMany:i.possibleHintDeliveryOne:e?i.possibleHintOrderMany:i.possibleHintOrderOne}function va(t){return t.reason==="same_merchant_day"||t.reason==="box_more"}function Dn(t){return t.length>0&&t.every(e=>e.reason==="box_more"&&e.candidateId===e.parcel.id)}var Ud=new Set(["same_reference","amazon_tracking","same_order","box_more","same_merchant"]);function wa(t){let e=new Map;for(let r of t){let n=Ud.has(r.reason)?r.reason:"",s=e.get(n);s?s.push(r):e.set(n,[r])}return[...e].map(([r,n])=>({key:r,hint:Hd(n),matches:n}))}function ka(t,e,r){let n=t.find(d=>d.id===r),s=new Set(n&&!n.restricted?n.origins:[]),a=null,o=0;for(let d of e){let u=d.restricted?0:d.origins.filter(h=>s.has(h)).length;u>o&&(a=d,o=u)}return a}var xa="var(--pink-color, #e91e63)",_t="mdi:package-up",Bd={email:i.pickupRuleEmail,next_working_day:i.pickupRuleNextWorkingDay,assumed:i.pickupRuleAssumed};function $a(t){let e=t?.replace(/\s+/g," ").trim();return e||null}function je(t,e){return t.received||t.picked_up!==null||k(t.day,e)<0}function Sa(t,e){return!t.restricted&&t.pickup!==null&&!je(t,e)}function Ta(t,e){return!t.restricted&&t.picked_up!==null&&!t.received&&k(t.day,e)>=0}function ve(t){return t.restricted?i.privateReturn:$a(t.merchant)??i.unknownSeller}function Fn(t){return t?Bd[t]:null}function Ra(t){return t.restricted?null:T(t)}function Ut(t,e){return t.received?i.returnReceived:t.picked_up!==null?i.returnPickedUp:t.pickup===null?i.returnStarted:je(t,e)?i.returnPickedUp:i.returnPickup}function Pa(t,e){let r=Ut(t,e),n=Ra(t);return n?`${r} \xB7 ${n}`:r}function Ea(t,e,r){let n=t.restricted?null:$a(t.merchant),s=[t.restricted?i.privateReturn:n?p(i.returnTo,{merchant:n}):i.returnPlain],a=$(t.day,e),o=t.picked_up===null?"":_e(t.picked_up,e);if(o)s.push(p(i.pickedUpOn,{date:o}));else if(t.pickup===null)s.push(p(i.returnStartedOn,{date:a}));else if(je(t,r))k(t.day,r)<=0&&s.push(p(i.pickedUpOn,{date:a}));else{s.push(p(i.pickupOn,{date:a}));let h=Fn(t.pickup_rule);h&&s.push(h)}t.received&&s.push(i.receivedByShopLabel);let d=Ra(t);d&&s.push(p(i.carrierIs,{carrier:d}));let u=he(t);return u&&s.push(u),(t.private||t.restricted)&&s.push(i.privateLabel),s.join(", ")}function Aa(t,e){return t.filter(r=>r.parcel_ids.includes(e))}var zd=2,Ca="; ";function me(t){return t.rides_with.length>0&&!t.restricted}function Hn(t,e,r){return t.status!=="delivered"?e:P(t.delivered_at,r)??P(t.status_time,r)}function Wd(t,e){return t<e?-1:t>e?1:0}function Ma(t,e){let r=bt(t)?.toLowerCase()??null,n=bt(e)?.toLowerCase()??null;return r===null||n===null?+(r===null)-+(n===null)||Pe(t,e):Wd(r,n)||Pe(t,e)}function yt(t,e,r,n,s){let a=new Map;t.forEach((u,h)=>{for(let f of u.members){let m=a.get(f.id);m?m.push(h):a.set(f.id,[h])}});let o=t.map(()=>[]),d=new Set;for(let u of e){if(!me(u))continue;let h=Hn(u,n,s);if(h===null)continue;let f=new Set;for(let m of u.rides_with)for(let g of a.get(m)??[]){let y=t[g];y&&r(y,h)&&f.add(g)}for(let m of f)o[m]?.push(u),d.add(u.id)}for(let u of o)u.sort(Ma);return{riders:o,folded:d}}function bt(t){return t.order_label?.replace(/\s+/gu," ").trim()||null}function La(t,e){return It(t.status)<It("out_for_delivery")&&e.some(r=>r.status==="out_for_delivery"&&r.rides_with.length===1)}function Un(t,e){if(t.status==="delivered"){let r=e.filter(n=>n.status!=="delivered").length;return{state:r?"unconfirmed":null,count:r}}if(It(t.status)<It("out_for_delivery")){let r=e.filter(n=>n.status==="out_for_delivery").length;return{state:r?"out":null,count:r}}return{state:null,count:0}}function Pr(t,e={}){if(!t.length)return null;let r=t.length,s=e.box?.status==="delivered"?i.heldVerb:i.holdVerb,a=e.more?p(i.holdMore,{count:String(r)}):null,{state:o,count:d}=e.box?Un(e.box,t):{state:null,count:0};if(e.short&&o)return p(i.holdShort,{line:p(s,{orders:a??String(r)}),state:p(o==="out"?i.holdShortOut:i.holdUnconfirmedSome,{count:String(d)})});let u=a??(r===1?i.holdOrdersOne:p(i.holdOrdersMany,{count:String(r)})),h=p(s,{orders:u});if(o){let w=d===r,_=o==="out"?w?i.holdOut:p(i.holdOutSome,{count:String(d)}):w?i.holdUnconfirmed:p(i.holdUnconfirmedSome,{count:String(d)});h=p(i.holdState,{line:h,state:_})}if(e.short)return h;let f=o==="unconfirmed"&&d<r?t.filter(w=>w.status!=="delivered"):t,m=f.map(bt).filter(w=>w!==null).slice(0,zd);if(!m.length)return h;let g=f.length-m.length,y=e.spoken?p(i.holdRestSpoken,{count:String(g)}):`+${g}`;return`${h}: ${m.join(Ca)}${g?`${Ca}${y}`:""}`}function Bn(t,e){return e.restricted?[]:t.filter(r=>me(r)&&r.rides_with.includes(e.id)).sort(Ma)}function Oa(t,e){if(!me(e))return[];let r=new Set(e.rides_with);return t.filter(n=>r.has(n.id)&&!n.restricted).sort(Pe)}function Le(t,e){let r=P(t.status_time,e.timeZone);switch(t.status){case"cancelled":return null;case"delivered":{let a=P(t.delivered_at,e.timeZone)??r;return a?{kind:"delivered",from:a,to:a}:null}case"returned":return r?{kind:"returned",from:r,to:r}:null;default:break}if(gt(t)){let a=r??e.today;return{kind:"pickup",from:a,to:Es(a,e.today)}}let{today:n}=e,s=D(t);return s?!t.archived&&k(s.end,n)<0?{kind:"late",from:n,to:n,expected:s.end}:{kind:"eta",from:s.start,to:s.end}:(t.status==="attempted"||t.status==="exception")&&r?!t.archived&&k(r,n)<0?{kind:"late",from:n,to:n,expected:r,since:!0}:{kind:"status",from:r,to:r}:null}function Er(t){return t.type==="parcel"?t.parcel.id:`return:${t.ret.id}`}function qe(t){return t.type==="parcel"&&t.placement.kind==="late"}function Na(t){return t.window_start??t.window_end??"~"}function dt(t,e){return t<e?-1:t>e?1:0}function jd(t,e){return dt(Na(t.parcel),Na(e.parcel))||dt(x(t.parcel).toLowerCase(),x(e.parcel).toLowerCase())||dt(t.parcel.id,e.parcel.id)}function qd(t,e){return dt(ve(t.ret).toLowerCase(),ve(e.ret).toLowerCase())||dt(t.ret.id,e.ret.id)}function Kd(t,e){let r=t.startCol-e.startCol||Number(qe(e))-Number(qe(t))||e.endCol-e.startCol-(t.endCol-t.startCol)||(t.type===e.type?0:t.type==="parcel"?-1:1);return r||(t.type==="parcel"&&e.type==="parcel"?jd(t,e):t.type==="return"&&e.type==="return"?qd(t,e):0)}function Gd(t,e){return k(t.placement.from,e)<=0&&k(t.placement.to,e)>=0}function Ia(t){return Mn(t,e=>Ln(e.parcel,e.placement.kind,e.placement.from,e.placement.to,e.placement.expected??"",e.placement.since?"since":"")).map(e=>({...e.reduce((n,s)=>Pe(s.parcel,n.parcel)<0?s:n),members:e.map(n=>n.parcel).sort(Pe)}))}function Da(t,e,r,n,s=[]){let a=Ps(e),o=ie(e,6),d=[];for(let _ of t){if(_.not_mine||_.archived&&!n.showArchived)continue;let b=Le(_,r);!b||k(b.to,e)<0||k(b.from,o)>0||d.push({type:"parcel",parcel:_,members:[_],placement:b,startCol:Math.max(0,ee(e,b.from)),endCol:Math.min(6,ee(e,b.to)),continuesBefore:k(b.from,e)<0,continuesAfter:k(b.to,o)>0,riders:[],lane:0})}let u=Ia(d.filter(_=>!me(_.parcel))),h=d.filter(_=>me(_.parcel)),{riders:f,folded:m}=yt(u,h.map(_=>_.parcel),Gd,r.today,r.timeZone),g=[...u.map((_,b)=>({..._,riders:f[b]??[]})),...Ia(h.filter(_=>!m.has(_.parcel.id)))];for(let _ of s){if(_.archived&&!n.showArchived||k(_.day,e)<0||k(_.day,o)>0)continue;let b=ee(e,_.day);g.push({type:"return",ret:_,day:_.day,startCol:b,endCol:b,continuesBefore:!1,continuesAfter:!1,lane:0})}g.sort(Kd);let y=[];for(let _ of[...g.filter(qe),...g.filter(b=>!qe(b))]){let b=a.map((X,fe)=>fe).slice(_.startCol,_.endCol+1),C=y.find(X=>b.every(fe=>!X[fe]));C||(C=a.map(()=>!1),y.push(C));for(let X of b)C[X]=!0;_.lane=y.indexOf(C)}let w=a.map((_,b)=>g.filter(C=>C.startCol<=b&&b<=C.endCol).sort((C,X)=>C.lane-X.lane));return{start:e,end:o,days:a,items:g,lanes:y.length,perDay:w,busy:w.map(_=>_.length>0)}}function Fa(t,e,r){let n=ie(e,6),s=Me(r.today)===e;return t.filter(a=>{if(!a.not_mine||a.restricted)return!1;let o=Le({...a,archived:!1},r);return o?k(o.to,e)>=0&&k(o.from,n)<=0:s&&re(a)}).sort((a,o)=>dt(x(a).toLowerCase(),x(o).toLowerCase())||dt(a.id,o.id))}function Ar(t,e){return t.attention.length>0||Le(t,e)?.kind==="late"}function Ha(t,e){let r=new Set;for(let n of t)Ar(n,e)&&r.add(n.shipment_group??n.id);return r.size}function Ua(t,e,r){let n=new Set,s=null;for(let a of t){let o=Le(a,r);!o||k(o.from,e)<=0||!Ar(a,r)||(n.add(a.shipment_group??a.id),(s===null||k(o.from,s)<0)&&(s=o.from))}return s===null?null:{count:n.size,first:s}}function zn(t){return t===null?i.stuckNoDays:t===1?i.stuckOne:p(i.stuckDays,{count:String(t)})}function Ba(t,e){switch(t.reason){case"window_missed":{let r=K(t.window_start,t.window_end,e);return r?p(i.noticeWindowMissed,{window:r}):i.windowMissedLabel}case"late":{if(!t.expected)return i.lateGroup;let r=$(t.expected,e,se);return p(t.since?i.noticeLateSince:i.noticeLate,{date:r})}case"stuck":{let r=zn(t.days),n=_e(t.last_news,e);return n?p(i.noticeStuck,{stuck:r,when:n}):p(i.noticeStuckNoWhen,{stuck:r})}case"delayed":{let r=_e(t.at,e);return r?p(i.noticeDelayed,{when:r}):i.noticeDelayedNoWhen}}}function Cr(t,e,r){return p(i.estimated,{date:M(t.start,t.end,e,r)})}function Vd({low:t,high:e}){return t!==e?p(i.estimateDayRange,{low:String(t),high:String(e)}):t===0?i.estimateSameDay:t===1?i.estimateOneDay:p(i.estimateDays,{count:String(t)})}function za(t,e){let r=String(t.samples),n=T(e)??i.estimateThisCarrier,s=t.scope==="shop_carrier"?p(i.estimateShopCarrier,{count:r,carrier:n}):t.scope==="carrier"?p(i.estimateCarrier,{count:r,carrier:n}):p(i.estimateShop,{count:r}),a=t.basis==="ordered"?i.estimateAfterOrder:i.estimateAfterShipping;return p(i.estimateReason,{deliveries:s,days:Vd(t),after:a})}function Ka(t,e,r){return e?.kind==="delivered"||e?.kind==="returned"||e?.kind==="late"||ye(t)?null:K(t.window_start,t.window_end,r)}var Ga={day:"numeric",month:"short"};function Va(t,e){return t?.kind!=="late"||!t.expected?null:ee(t.expected,t.from)<=6?Bs(t.expected,e):$(t.expected,e,Ga)}function Yd(t,e){let r=Va(t,e);return r&&p(t?.since?i.lateSince:i.lateExpected,{date:r})}function Qd(t,e){let r=Va(t,e);return r&&p(t?.since?i.lateSinceLabel:i.lateExpectedLabel,{date:r})}function Ya(t,e,r,n){let s=ye(t)?null:n?Qd(e,r):Yd(e,r);if(s)return s;let a=t.attention[0];switch(a?.reason){case"window_missed":{let o=K(a.window_start,a.window_end,r);return o?p(n?i.windowMissedAtLabel:i.windowMissedAt,{window:o}):n?i.windowMissedLabel:i.windowMissed}case"late":{if(!a.expected)return i.lateGroup;let o=$(a.expected,r,Ga),d=a.since?n?i.lateSinceLabel:i.lateSince:n?i.lateExpectedLabel:i.lateExpected;return p(d,{date:o})}case"stuck":return zn(a.days);case"delayed":return i.delayed;default:return null}}function Qa(t,e,r){return Ya(t,e??null,r,!1)}function Za(t){return!t.restricted&&T(t)===null}function Ja(t){return t!==void 0&&t>1?p(i.packages,{count:String(t)}):null}function Kn(t){return t.restricted?null:vt(t.merchant)??vt(t.name)}function Ke(t){return t.restricted?i.privateParcel:Kn(t)??i.unknownSeller}function Gn(t){if(t.restricted)return null;let e=vt(t.pickup_code);return e?p(i.pin,{code:e}):null}function Xa(t,e){let r=e.placement??null,n=[],s=T(t);if(s&&n.push(s),e.showStatus||ye(t)){let u=e.showStatus?te(t):Js(t);u&&n.push(u)}let a=Ja(e.count);a&&n.push(a),e.showRange&&r&&r.from!==r.to&&n.push(M(r.from,r.to,e.locale));let o=Ka(t,r,e.locale);o&&n.push(o);let d=e.showEstimate?eo(t):null;return d&&n.push(Cr(d,e.locale)),Za(t)&&n.push(i.carrierNotKnown),n.join(" \xB7 ")}function Wn(t,e,r){let n=t.customs,s=Dt(n);if(s)return s;if(n?.payment&&n.pay_by){let a=$(n.pay_by,r);return p(i.payCustomsBy,{date:n.pay_by_typical?`${a} (${i.typical})`:a})}return p(n?.payment?i.payCustomsHeldSince:i.heldAtCustomsSince,{date:e})}function Wa(t,e,r){let n=r.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,s=P(t.status_time,n);return s?$(s,r):e}function eo(t){return t.restricted||D(t)!==null?null:t.estimate}var Zd=/^\d{1,3}\s*[x×]\s+/i,Jd=/\s*(?:[,;(|[]|\s[-–—]\s)/,ja=8;function vt(t){if(typeof t!="string")return null;let e=t.replace(/\s+/g," ").trim();return e||null}function to(t){let e=t.replace(Zd,""),r=e.search(Jd);return(r>0?e.slice(0,r):e).trim()||t}function ro(t){let e=to(t).split(" ").slice(0,3);for(;e.length>1&&e.join(" ").length>24;)e.pop();return e.join(" ")}function Xd(t){let e=to(t).split(" "),r=e[0]??t;return r.length<4&&e.length>1?`${r} ${e[1]}`:r}function he(t){if(t.restricted)return null;let e=(t.carried_orders??0)>1?vt(t.name??null):null;if(e)return e;let r=(t.items??[]).map(vt).filter(a=>a!==null);if(r.length===0)return null;if(r.length===1)return r[0]??null;let n=r.map(r.length===2?ro:Xd),s=n.slice(0,ja);return n.length>ja&&s.push("\u2026"),`${p(i.itemsCount,{count:String(r.length)})} \xB7 ${s.join(", ")}`}function Bt(t){let e=/^(.+;)\s*(\+\d+)$/su.exec(t);return e?.[1]&&e[2]?[e[1],e[2]]:null}function no(t){let e=(t.items??[]).map(vt).filter(s=>s!==null),r=e[0];if(t.restricted||r===void 0)return null;let n=ro(r);return e.length>1?p(i.itemsMore,{name:n,count:String(e.length-1)}):n}function io(t){let e=t.length===1?t[0]:void 0;if(e!==void 0){let n=he(e);return n?p(i.possibly,{items:n}):null}let r=[...new Set(t.map(no).filter(n=>n!==null))];return r.length?p(i.possibly,{items:r.join(i.possiblyOr)}):null}function so(t,e){let{locale:r}=e,n=e.placement??null,s=Ya(t,n,r,!0),a=s?[s,Ke(t)]:[Ke(t)],o=Ja(e.count);o&&a.push(o);let d=T(t);d?a.push(p(i.carrierIs,{carrier:d})):Za(t)&&a.push(i.carrierNotKnownLabel);let u=te(t),h=n?$(n.from,r):"";switch(n?.kind){case"delivered":a.push(p(i.deliveredOn,{date:h}));break;case"returned":a.push(p(i.returnedOn,{date:h}));break;case"pickup":{let g=be(t)?Tn(t.pickup_point):null;a.push(g?p(i.waitingForPickupSince,{point:g,date:h}):p(i.readyForPickupSince,{date:h})),be(t)&&a.push(i.afterMissedDelivery);break}case"status":a.push(ye(t)?Wn(t,h,r):p(i.statusOn,{status:u,date:h}));break;case"late":ye(t)?a.push(Wn(t,Wa(t,h,r),r)):u&&a.push(u);break;case"eta":if(ye(t)){a.push(Wn(t,Wa(t,h,r),r));break}u&&a.push(u),a.push(p(i.expectedOn,{date:M(n.from,n.to,r)}));break;default:{u&&a.push(u);let g=n?null:eo(t);g&&a.push(p(i.estimatedOn,{date:M(g.start,g.end,r)}));break}}let f=Ka(t,n,r);f&&a.push(f);let m=he(t);if(m?a.push(m):e.possibly&&!t.restricted&&a.push(e.possibly),e.tag&&!t.restricted&&a.push(e.tag),e.mayHold&&!t.restricted&&a.push(e.mayHold),!t.restricted){t.ai?a.push(i.aiBadgeLabel):t.ai_filled&&a.push(i.aiFilledLabel),t.auto_merged&&a.push(i.autoMergedLabel),t.inferred&&a.push(i.inferredLabel),t.awaiting_number&&a.push(i.awaitingNumberLabel);let g=Gn(t);g?a.push(g):t.has_code&&a.push(i.hasCode)}return(t.private||t.restricted)&&a.push(i.privateLabel),e.continuesBefore&&a.push(i.continuesBefore),e.continuesAfter&&a.push(i.continuesAfter),a.join(", ")}function G(t){let e=t?.trim();if(!e)return null;if(e.length<=6)return e;let r=e.replace(/[^0-9a-z_]/gi,""),n="",s=0;for(let a=r.length-1;a>=0&&s<5;a-=1){let o=r.charAt(a);n=o+n,o!=="_"&&(s+=1)}return`\u2026${n.replace(/^_+/,"")}`}var jn=3;function ec(t){let e=t.restricted?[]:t.senders??[];if(!e.length)return null;let r=e.slice(0,jn).map(n=>{let s=n.source!=="email",a=n.count<=1,o=s?a?i.candidateUpdate:i.candidateUpdates:a?i.candidateEmail:i.candidateEmails;return p(o,{count:String(n.count),name:n.name})});return e.length>jn&&r.push(p(i.candidateMore,{count:String(e.length-jn)})),r.join(", ")}function tc(t){let e=t.restricted?[]:t.senders??[],r=n=>n.source!=="email";return e.length&&e.every(r)?i.trackingNoItems:e.some(n=>n.carrier)&&e.every(n=>n.carrier||r(n))?i.carrierEmailsNoItems:i.itemsNotKnown}function rc(t,e){let r=t.delivered_at??t.status_time,n=t.delivered_at?t.delivered_undated:t.status_undated,s=t.delivered_at?t.delivered_timeless:t.status_timeless;if(n)return s&&le(r,e)||i.dateNotKnownInline;if(!t.inferred){let d=_e(r,e);if(d)return d}let a=e.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,o=P(r,a);return o?M(o,o,e):null}function zt(t,e){let r=t.amazon_tracking;if(!r)return null;let n=r.timeless?le(r.delivered,e):_e(r.delivered,e);return n?r.place?p(i.amazonTrackingAt,{when:n,place:r.place}):p(i.amazonTracking,{when:n}):null}function wt(t,e){let r=[te(t)];if(re(t)){let o=D(t);r.push(o?M(o.start,o.end,e):null,K(t.window_start,t.window_end,e))}else r.push(rc(t,e));let n=[T(t)??i.carrierNotKnown],s=G(t.tracking_number);s&&n.push(p(i.numberTail,{tail:s}));let a=G(t.order_numbers[0]);return a&&n.push(p(i.orderTail,{tail:a})),{title:Ke(t),when:r.filter(Boolean).join(" \xB7 "),carrier:n.join(" \xB7 "),items:he(t),emails:ec(t),noItems:tc(t)}}function qa(t,e,r){return e&&t===e?i.dayToday:e&&ee(e,t)===1?i.dayTomorrow:M(t,t,r)}function we(t){let e=T(t),r=G(t.tracking_number);return e&&r?`${e} ${r}`:e??r??x(t)}function Vn(t){if(t.restricted)return x(t);let e=t.items.find(s=>s.trim()!=="")?.trim(),r=G(t.order_numbers[0]),n=[e,r?p(i.orderTail,{tail:r}):null].filter(s=>!!s);return n.length?n.join(" \xB7 "):x(t)}function Mr(t){return t==="same_merchant"}function ao(t,e){let[r,n]=t.tracking_number||!e.tracking_number?[t,e]:[e,t];return{order:Vn(n),box:we(r)}}function Lr(t,e,r){let n=T(t),s=G(t.tracking_number),a=G(t.order_numbers[0]),o=a?p(i.orderTail,{tail:a}):null,d=n??i.carrierNotKnown;s?d=n?`${n} ${s}`:s:o&&(d=n?`${n} \xB7 ${o}`:o);let u=e.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,f=t.status==="delivered"&&!t.delivered_undated?P(t.delivered_at,u):null;if(f)return`${d}, ${p(i.packageDelivered,{date:qa(f,r,e)})}`;let m=re(t)?D(t):null;if(!m)return d;let g=m.start===m.end?qa(m.start,r,e):M(m.start,m.end,e);return`${d}, ${p(i.packageDue,{date:g})}`}function Wt(t,e){let r=wt(t,e);return[r.title,r.items,r.carrier,r.when].filter(Boolean).join(" \xB7 ")}var qn=3;function oo(t){let e=t.slice(0,qn).map(r=>{let n=no(r)??Ke(r),s=G(r.order_numbers[0]);return s?p(i.couldAlsoBeOrder,{items:n,tail:s}):n});return e.length?(t.length>qn&&e.push(p(i.candidateMore,{count:String(t.length-qn)})),p(i.couldAlsoBe,{list:e.join("; ")})):null}var Yn=2,Or=50,nc=3,ic={day:"numeric",month:"long",year:"numeric"};function qt(t){return t.normalize("NFD").replace(/\p{M}+/gu,"").toLowerCase().replace(/\s+/g," ").trim()}function co(t){return qt(t).replace(/[\s\-\u2010-\u2015]+/g,"")}function Qn(t,e){return t.delivered_at&&!t.delivered_undated?P(t.delivered_at,e):t.eta_start?t.eta_start:t.status_time&&!t.status_undated?P(t.status_time,e):null}function uo(t,e=null){if(t.restricted)return null;let r=G(t.tracking_number),n=he(t)??(r?p(i.numberTail,{tail:r}):null);return!e||n===e?n??e:n?`${n} \xB7 ${e}`:e}function Zn(t){let e=[];return t.not_mine?e.push(i.searchNotMine):t.archived&&e.push(i.archived),t.private&&e.push(i.private),e}function jt(t){return t.filter(e=>typeof e=="string"&&e.trim()!=="")}function sc(t,e,r){let n=jt([t.eta_start,t.eta_end,t.delivered_at&&!t.delivered_undated?P(t.delivered_at,r):null]);return[...new Set(n)].flatMap(s=>[s,$(s,e,ic)])}function ac(t,e,r){let n=[x(t),de(t.status),te(t),...Zn(t),...sc(t,e,r)],s=t.restricted?[]:jt([t.tracking_number,...t.order_numbers,...t.references]);return t.restricted||n.push(...jt([t.merchant,t.seller,t.name,T(t)]),...jt(t.items),...jt([t.pickup_point]),...s),{parcel:t,day:Qn(t,r),text:qt(n.join(`
`)),numbers:s.map(co)}}var lo=new WeakMap;function oc(t,e,r){let n=`${e.language}|${r}`,s=lo.get(t);if(s&&s.key===n)return s.entries;let a=t.map(o=>ac(o,e,r));return lo.set(t,{key:n,entries:a}),a}function lc(t,e,r){return e.every(n=>t.text.includes(n))?!0:r.length>=nc&&/\d/.test(r)&&t.numbers.some(n=>n.includes(r))}function po(t,e,r,n){let s=qt(e);if(s.length<Yn)return[];let a=s.split(" "),o=co(e);return oc(t,r,n).filter(d=>lc(d,a,o)).sort((d,u)=>d.day!==u.day?d.day===null?1:u.day===null?-1:k(u.day,d.day):d.parcel.id<u.parcel.id?-1:d.parcel.id>u.parcel.id?1:0).map(d=>d.parcel)}function dc(t){return`${Ke(t)}
${he(t)??""}`.normalize("NFC").toLocaleLowerCase()}function cc(t){let e=G(t.order_numbers[0]),r=G(t.tracking_number);return[...e?[p(i.orderTail,{tail:e})]:[],...r?[p(i.numberTail,{tail:r})]:[]]}function Ge(t){let e=new Map;for(let n of t){let s=$r(n.parcel,n.members??[n.parcel]);if(s.restricted)continue;let a=dc(s);e.set(a,[...e.get(a)??[],s])}let r=new Map;for(let n of e.values()){if(n.length<2)continue;let s=n.map(cc);n.forEach((a,o)=>{let u=(s[o]??[]).find(h=>s.every((f,m)=>m===o||!f.includes(h)));u&&r.set(a.id,u)})}return r}var uc=500;function ho(t,e){return qt(t).length<Yn?"":e===0?i.searchNone:e===1?i.searchOne:p(i.searchMany,{count:e})}var Jn=class extends q{static properties={parcels:{attribute:!1},locale:{attribute:!1},timeZone:{attribute:!1},_query:{state:!0},_announced:{state:!0}};static styles=[N,Q,R`
      .search-field {
        width: 100%;
        box-sizing: border-box;
      }
      .results {
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .results li + li {
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .result {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        width: 100%;
        padding: 10px 4px;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        text-align: start;
        cursor: pointer;
      }
      .result:hover {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 6%, transparent);
      }
      .result:focus-visible {
        outline: 2px solid var(--primary-color, #03a9f4);
        outline-offset: -2px;
      }
      .result-title {
        flex: 1 1 100%;
        font-weight: 500;
      }
      .result-line {
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
    `];onOpen=null;_announceTimer;constructor(){super(),this.parcels=[],this.locale=pe(void 0),this.timeZone="UTC",this._query="",this._announced=""}async open(e=null){this._query="",this._announced="",await this.showDialog(e)}dialogClosed(){clearTimeout(this._announceTimer),this._query="",this._announced=""}disconnectedCallback(){super.disconnectedCallback(),clearTimeout(this._announceTimer)}get results(){return po(this.parcels,this._query,this.locale,this.timeZone)}renderContent(){let e=this.results,r=e.slice(0,Or),n=ho(this._query,e.length),s=Ge(r.map(a=>({parcel:a})));return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.searchTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <label class="field-label" for="search-query">${i.searchLabel}</label>
        <input
          id="search-query"
          class="search-field"
          type="search"
          autocomplete="off"
          spellcheck="false"
          enterkeyhint="search"
          aria-describedby="search-hint"
          aria-controls="search-results"
          data-autofocus
          .value=${this._query}
          @input=${this._onInput}
          @keydown=${this._onQueryKey}
        />
        <p class="hint" id="search-hint">${i.searchHint}</p>
        <p class="hint" data-count>${n}</p>
        <p class="sr-only" role="status">${this._announced}</p>
        <ul
          class="results"
          id="search-results"
          aria-label=${i.searchResults}
          @keydown=${this._onResultKey}
        >
          ${H(r,a=>a.id,a=>this._renderResult(a,s.get(a.id)??null))}
        </ul>
        ${e.length>Or?l`<p class="hint" data-more>${p(i.searchMore,{count:Or})}</p>`:c}
      </div>
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${i.close}</button>
      </div>
    `}_renderResult(e,r=null){let n=Qn(e,this.timeZone),s=te(e),a=n?`${s} \xB7 ${$(n,this.locale,Re)}`:s,o=uo(e,r);return l`<li>
      <button
        type="button"
        class="result"
        data-result=${e.id}
        @click=${d=>this._openResult(e,d.currentTarget)}
      >
        <span class="result-title">${x(e)}</span>
        <span class="result-line">${a}</span>
        ${o?l`<span class="result-line" data-detail>${o}</span>`:c}
        ${Zn(e).map(d=>l`<span class="badge">${d}</span>`)}
      </button>
    </li>`}_onInput(e){this._query=e.currentTarget.value,clearTimeout(this._announceTimer),this._announceTimer=setTimeout(()=>{this._announced=ho(this._query,this.results.length)},uc)}_openResult(e,r){this.onOpen?.(e,r)}_resultButtons(){return[...this.renderRoot.querySelectorAll("button.result")]}_onQueryKey(e){if(e.key!=="ArrowDown")return;let r=this._resultButtons()[0];r&&(e.preventDefault(),r.focus())}_onResultKey(e){let r=this._resultButtons(),n=r.indexOf(e.target);if(n<0)return;let s;if(e.key==="ArrowDown")s=r[Math.min(n+1,r.length-1)];else if(e.key==="ArrowUp")s=n===0?this.renderRoot.querySelector("#search-query")??void 0:r[n-1];else if(e.key==="Home")s=r[0];else if(e.key==="End")s=r[r.length-1];else return;e.preventDefault(),s?.focus()}};O("parcels-search-dialog",Jn);var pc=[3,12],hc=31,mc="unknown",fc={month:"short",year:"numeric"};function ke(t){return typeof t=="number"&&Number.isInteger(t)&&t>=0?t:0}function Xn(t){return typeof t=="number"&&Number.isFinite(t)&&t>=0?t:null}function bo(t){let e=typeof t=="object"&&t!==null?t:{};return{delivered:ke(e.delivered),inferred:ke(e.inferred),timed:ke(e.timed),typical_days:Xn(e.typical_days),slowest_days:Xn(e.slowest_days),promised:ke(e.promised),on_time:ke(e.on_time),early:ke(e.early),late:ke(e.late),on_time_percent:Xn(e.on_time_percent),missed:ke(e.missed),pickups:ke(e.pickups)}}function mo(t,e){return Array.isArray(t)?t.flatMap(r=>{if(typeof r!="object"||r===null)return[];let n=r,s=n[e];if(typeof s!="string"||s==="")return[];let a=typeof n.name=="string"&&n.name!==""?n.name:null;return[{key:s,name:a,...bo(n)}]}):[]}function gc(t){if(typeof t!="object"||t===null)return null;let e=t;return typeof e.from!="string"||typeof e.to!="string"?null:{from:e.from,to:e.to,months:ke(e.months),private_not_counted:ke(e.private_not_counted),total:bo(e.total),carriers:mo(e.carriers,"carrier"),shops:mo(e.shops,"shop")}}function ei(t,e){return t.name?t.name:t.key===mc?e==="carriers"?i.statsUnknownCarrier:i.statsUnknownShop:t.key}function fo(t,e){switch(e){case"typical":return t.typical_days;case"slowest":return t.slowest_days;case"on_time":return t.promised?t.on_time/t.promised:null;case"name":return null;default:return t[e]}}function _c(t,e,r){let n=(s,a)=>ei(s,r).localeCompare(ei(a,r),void 0,{sensitivity:"base"});return[...t].sort((s,a)=>{if(e.key==="name")return e.descending?n(a,s):n(s,a);let o=fo(s,e.key),d=fo(a,e.key);return o===null||d===null?o===d?n(s,a):o===null?1:-1:o!==d?e.descending?d-o:o-d:n(s,a)})}function go(t){return t===null?"\u2014":t>=hc?i.statsDaysMore:t===1?i.statsDay:p(i.statsDays,{count:t})}function bc(t){if(!t.promised)return"\u2014";let e=p(i.statsOnTimeOf,{count:t.on_time,total:t.promised});return t.on_time_percent===null?e:`${e} \xB7 ${p(i.statsPercent,{percent:t.on_time_percent})}`}var yc=[{key:"delivered",label:()=>i.statsDelivered},{key:"typical",label:()=>i.statsTypical},{key:"slowest",label:()=>i.statsSlowest},{key:"on_time",label:()=>i.statsOnTime},{key:"early",label:()=>i.statsEarly},{key:"late",label:()=>i.statsLate},{key:"missed",label:()=>i.statsMissed},{key:"pickups",label:()=>i.statsPickups}];function _o(t){return[t.delivered,go(t.typical_days),t.slowest_days===null?"\u2014":p(i.statsApprox,{value:go(t.slowest_days)}),bc(t),t.promised?t.early:"\u2014",t.promised?t.late:"\u2014",t.missed,t.pickups]}var ti=class extends q{static properties={locale:{attribute:!1},_months:{state:!0},_group:{state:!0},_sort:{state:!0},_stats:{state:!0},_overflows:{state:!0}};static styles=[N,Q,R`
      .toggles {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        margin-bottom: 12px;
      }
      .toggles [role="group"] {
        display: flex;
        gap: 4px;
      }
      /* Wider than the dialog, the table scrolls sideways; shadows at the
         edges say there are more columns that way, as do the hint above it
         and the name column, which stays put. */
      .table-wrap {
        --parcels-surface: var(
          --ha-dialog-surface-background,
          var(--mdc-theme-surface, var(--card-background-color, #fff))
        );
        overflow-x: auto;
        max-width: 100%;
        min-width: 0;
        margin: 8px 0 12px;
        background:
          linear-gradient(to right, var(--parcels-surface) 30%, transparent) left / 32px 100%
            no-repeat local,
          linear-gradient(to left, var(--parcels-surface) 30%, transparent) right / 32px 100%
            no-repeat local,
          radial-gradient(farthest-side at 0 50%, rgba(0, 0, 0, 0.28), transparent) left /
            14px 100% no-repeat scroll,
          radial-gradient(farthest-side at 100% 50%, rgba(0, 0, 0, 0.28), transparent) right /
            14px 100% no-repeat scroll;
      }
      .table-wrap:focus-visible {
        outline: 2px solid var(--primary-color, #03a9f4);
        outline-offset: 2px;
      }
      .scroll-hint {
        display: flex;
        align-items: center;
        gap: 4px;
        margin: 4px 0 0;
      }
      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.875rem;
      }
      th,
      td {
        padding: 6px 8px;
        text-align: end;
        white-space: nowrap;
        border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      th:first-child,
      td:first-child {
        position: sticky;
        inset-inline-start: 0;
        z-index: 1;
        text-align: start;
        white-space: normal;
        min-width: 8rem;
        background: var(--parcels-surface);
      }
      th {
        font-weight: 500;
        color: var(--secondary-text-color, #727272);
      }
      th button {
        padding: 0;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        cursor: pointer;
      }
      tfoot td {
        font-weight: 500;
        border-bottom: 0;
      }
      .notes {
        margin: 0;
        padding-inline-start: 20px;
      }
      .notes li + li {
        margin-top: 4px;
      }
    `];_onResize=()=>this._measure();_request=0;constructor(){super(),this.locale=pe(void 0),this._months=3,this._group="carriers",this._sort={key:"delivered",descending:!0},this._stats=null,this._overflows=!1}connectedCallback(){super.connectedCallback(),globalThis.addEventListener?.("resize",this._onResize)}disconnectedCallback(){globalThis.removeEventListener?.("resize",this._onResize),super.disconnectedCallback()}updated(e){super.updated(e),this._measure()}_measure(){let e=this.renderRoot?.querySelector?.(".table-wrap"),r=e?e.scrollWidth>e.clientWidth+1:!1;r!==this._overflows&&(this._overflows=r)}async open(e=null){this._stats=null,await this.showDialog(e),await this._load()}dialogClosed(){this._stats=null,this._request+=1}async _load(){let e=this.hass;if(!e||!this.isOpen)return;this._request+=1;let r=this._request;this._stats=null,this._error=null;try{let n=await L(e,"statistics",{months:this._months});if(r!==this._request||!this.isOpen)return;this._stats=gc(n),this._stats===null&&(this._error=i.statsFailed)}catch(n){r===this._request&&this.isOpen&&(this._error=p(i.actionFailed,{message:B(n)}))}}_setMonths(e){e!==this._months&&(this._months=e,this._load())}_sortBy(e){let r=this._sort;this._sort=r.key===e?{key:e,descending:!r.descending}:{key:e,descending:e!=="name"}}renderContent(){let e=this._stats;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.statsTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <div class="toggles">
          <div role="group" aria-label=${i.statsPeriod}>
            ${pc.map(r=>l`<button
                type="button"
                class="filter-btn"
                data-months=${r}
                aria-pressed=${this._months===r?"true":"false"}
                @click=${()=>this._setMonths(r)}
              >
                ${r===3?i.statsLast3:i.statsLast12}
              </button>`)}
          </div>
          <div role="group" aria-label=${i.statsGroup}>
            ${["carriers","shops"].map(r=>l`<button
                type="button"
                class="filter-btn"
                data-group=${r}
                aria-pressed=${this._group===r?"true":"false"}
                @click=${()=>{this._group=r}}
              >
                ${r==="carriers"?i.statsCarriers:i.statsShops}
              </button>`)}
          </div>
        </div>
        ${e?this._renderStats(e):this._error?c:l`<p class="hint" role="status">${i.statsLoading}</p>`}
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      <div class="dialog-actions">
        <button type="button" class="btn" data-autofocus @click=${this.closeDialog}>
          ${i.close}
        </button>
      </div>
    `}_monthText(e){return $(`${e}-01`,this.locale,fc)}_renderStats(e){let r=this._group,n=_c(r==="carriers"?e.carriers:e.shops,this._sort,r),s=e.total.delivered,a=p(s===1?i.statsSummaryOne:i.statsSummary,{count:s,from:this._monthText(e.from),to:this._monthText(e.to)}),o=e.private_not_counted;return l`<p class="hint" role="status" data-summary>
        ${a}${o?l` ${o===1?i.statsPrivateOne:p(i.statsPrivate,{count:o})}`:c}
      </p>
      ${n.length?this._renderTable(n,e.total,r):l`<p>${i.statsNone}</p>`}
      <ul class="notes hint">
        <li>${i.statsNoteOnTime}</li>
        <li>${i.statsNoteDays}</li>
        <li>${i.statsNoteCount}</li>
      </ul>`}_renderTable(e,r,n){let s=n==="carriers"?i.statsCarrier:i.statsShop;return l`${this._overflows?l`<p class="hint scroll-hint" data-scroll-hint>
            <ha-icon icon="mdi:gesture-swipe-horizontal" aria-hidden="true"></ha-icon>
            ${i.statsScrollHint}
          </p>`:c}
      <div class="table-wrap" role="region" aria-label=${i.statsTitle} tabindex="0">
      <table>
        <caption class="sr-only">
          ${i.statsTitle}
        </caption>
        <thead>
          <tr>
            ${this._header("name",s)}
            ${yc.map(a=>this._header(a.key,a.label()))}
          </tr>
        </thead>
        <tbody>
          ${e.map(a=>l`<tr data-row=${a.key}>
              <th scope="row">${ei(a,n)}</th>
              ${_o(a).map(o=>l`<td>${o}</td>`)}
            </tr>`)}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">${i.statsAll}</th>
            ${_o(r).map(a=>l`<td>${a}</td>`)}
          </tr>
        </tfoot>
      </table>
    </div>`}_header(e,r){let n=this._sort.key===e,s=n?this._sort.descending?"descending":"ascending":"none";return l`<th scope="col" aria-sort=${s}>
      <button
        type="button"
        data-sort=${e}
        title=${p(i.statsSortBy,{column:r})}
        @click=${()=>this._sortBy(e)}
      >
        ${r}${n?this._sort.descending?" \u2193":" \u2191":""}
      </button>
    </th>`}};O("parcels-stats-dialog",ti);var Oe=Fe(class extends $e{constructor(t){if(super(t),t.type!==ae.ATTRIBUTE||t.name!=="class"||t.strings?.length>2)throw Error("`classMap()` can only be used in the `class` attribute and must be the only part in the attribute.")}render(t){return" "+Object.keys(t).filter(e=>t[e]).join(" ")+" "}update(t,[e]){if(this.st===void 0){this.st=new Set,t.strings!==void 0&&(this.nt=new Set(t.strings.join(" ").split(/\s/).filter(n=>n!=="")));for(let n in e)e[n]&&!this.nt?.has(n)&&this.st.add(n);return this.render(e)}let r=t.element.classList;for(let n of this.st)n in e||(r.remove(n),this.st.delete(n));for(let n in e){let s=!!e[n];s===this.st.has(n)||this.nt?.has(n)||(s?(r.add(n),this.st.add(n)):(r.remove(n),this.st.delete(n)))}return W}});function U(t){if(typeof t!="string")return null;let e=t.trim();if(!e)return null;let r;try{r=new URL(e)}catch{return null}return r.protocol!=="https:"||!r.hostname||r.username||r.password?null:r.href}var yo={parcel:/^p_[0-9a-f]{1,64}$/,return:/^ret_[0-9a-f]{1,64}$/};function vo(t){return Object.hasOwn(yo,t)}function wo(t){try{return decodeURIComponent(t.replaceAll("+"," "))}catch{return t}}function ko(t){return t.replace(/^\?/,"").split("&").filter(e=>e!=="")}function xo(t){let e=t.indexOf("=");return wo(e<0?t:t.slice(0,e))}function $o(t){for(let e of ko(t)){let r=xo(e);if(!vo(r))continue;let n=e.indexOf("="),s=n<0?"":wo(e.slice(n+1));if(yo[r].test(s))return{kind:r,id:s}}return null}function So(t){let e=ko(t),r=e.filter(n=>!vo(xo(n)));return r.length===e.length?t:r.length?`?${r.join("&")}`:""}function Nr(t){let e=CSS.escape(t);return`.chip[data-parcels~="${e}"] button.chip-main, .chip[data-riders~="${e}"] button.chip-main`}function To(t,e,r,n){let s=e?"true":"false";return l`<div class="merge-note">
    <ha-icon icon=${t.icon} aria-hidden="true"></ha-icon>
    <span class="merge-label"
      >${t.label}${t.detail?l` <span class="merge-detail">${t.detail}</span>`:c}</span
    >
    <button
      type="button"
      class="link-btn"
      aria-label=${t.undoLabel}
      aria-disabled=${s}
      @click=${r}
    >
      ${i.undo}
    </button>
    <button
      type="button"
      class="link-btn"
      aria-label=${t.keepLabel}
      aria-disabled=${s}
      @click=${n}
    >
      ${i.keep}
    </button>
  </div>`}function vc(t,e,r){let n=r&&(t.tracking_number?.trim()??null)||null;return{title:n?`${e} ${n}`:e,detail:n}}function wc(t,e,r){let{title:n,detail:s}=e;return To({icon:"mdi:call-merge",label:i.autoMerged,detail:s,undoLabel:p(i.undoMergeLabel,{title:n}),keepLabel:p(i.keepMergeLabel,{title:n})},r.busy,()=>r.onUndoMerge(t),()=>r.onKeepMerge(t))}function kc(t,e,r){let{title:n,detail:s}=e;return To({icon:"mdi:package-variant-closed-check",label:i.inferred,detail:s,undoLabel:p(i.undoInferredLabel,{title:n}),keepLabel:p(i.keepInferredLabel,{title:n})},r.busy,()=>r.onUndoInferred(t),()=>r.onKeepInferred(t))}function xc(t,e,r){let{title:n}=e,s=U(t.order_link),a=r.onAddNumber;return l`<div class="merge-note" data-awaiting-number>
    <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
    <span class="merge-label">${i.awaitingNumber}</span>
    ${s?l`<a
          class="link-btn"
          href=${s}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${`${p(i.openOrderPageLabel,{title:n})} ${i.opensInNewTab}`}
          >${i.openOrderPage}</a
        >`:c}
    ${a?l`<button
          type="button"
          class="link-btn"
          aria-label=${p(i.addTrackingNumberLabel,{title:n})}
          @click=${o=>a(t,o.currentTarget)}
        >
          ${i.addTrackingNumber}
        </button>`:c}
  </div>`}var ri="\xA0";function $c(t){let e=Bt(t);return e?l`<span class="chip-items orders"
    ><span class="chip-orders">${e[0]}</span><span class="chip-more">${e[1]}</span></span
  >`:null}function Sc(t,e,r){return r?l`<span class=${Oe({"chip-items":!0,orders:!0,...e})}
    ><span class="chip-orders">${t}</span><span class="chip-more" data-tag>· ${r}</span></span
  >`:l`<span class=${Oe({"chip-items":!0,...e})}>${t}</span>`}var Tc=24;function Rc(t,e,r){let n=Bt(t);return l`<span
    class=${Oe({"chip-hold":!0,unconfirmed:r,long:e.length>Tc})}
    data-may-hold
    ><span class="may-full"
      >${n?l`<span class="chip-orders">${n[0]}</span><span class="chip-more">${n[1]}</span>`:l`<span class="chip-orders">${t}</span>`}</span
    ><span class="may-short">${e}</span></span
  >`}function kt(t,e){let{locale:r}=e,n=e.placement??null,s=e.members&&e.members.length>1?e.members:[t],a=s.length>1,o=$r(t,s),d=o.restricted?[]:e.riders??[],{state:u}=Un(o,d),h=La(o,d)?{...o,status:"out_for_delivery"}:o,f=x(h),m=Gn(h),g=he(h),y=h.restricted?null:e.tag??null,w={box:o,more:g!==null},_=Pr(d,w),b=g===null&&_===null&&!h.restricted?e.possibly??null:null,C=g!==null&&h.carried_orders>1?$c(g):null,X=so(h,{locale:r,placement:n,count:s.length,continuesBefore:e.continuesBefore,continuesAfter:e.continuesAfter,possibly:b,mayHold:Pr(d,{...w,spoken:!0}),tag:y}),fe=_?Rc(_,Pr(d,{...w,short:!0})??_,u==="unconfirmed"):null,Yt=Xa(h,{locale:r,placement:n,count:s.length,showStatus:e.showStatus,showRange:e.showRange,showEstimate:e.showEstimate}),et=Qa(h,n,r),Tt={chip:!0,late:n?.kind==="late",attention:et!==null,"cont-before":e.continuesBefore===!0,"cont-after":e.continuesAfter===!0,returned:h.status==="returned"},Rt={...e.position,"--chip-color":mt(Nt(h))},Pt=l`<span class="chip-row" aria-hidden=${h.restricted?"true":c}>
    ${e.continuesBefore?l`<span class="cont">‹</span>`:c}
    ${e.statusIcon?l`<ha-icon class="status-icon" icon=${Ys(Nt(h))} aria-hidden="true"></ha-icon>`:h.status==="delivered"?l`<span class="check">✓</span>`:c}
    <span class="chip-text">
      ${et?l`<span class="chip-flag">${et}</span>`:c}
      <span class=${Oe({"chip-title":!0,unknown:!h.restricted&&Kn(h)===null})}
        >${Ke(h)}</span
      >
      <span class="chip-line">
        <span class="chip-meta">${Yt||ri}</span>
        ${m?l`<span class="chip-pin">${m}</span>`:c}
      </span>
      ${C??(g===null&&fe?fe:Sc(g??b??(h.restricted?ri:i.itemsNotKnown),{unknown:g===null&&b===null&&!h.restricted,possibly:b!==null},y))}
      ${g!==null&&fe?fe:c}
    </span>
    ${(h.ai||h.ai_filled)&&!h.restricted?l`<span class="badge ai">${i.aiBadge}</span>`:c}
    ${h.has_code&&!m&&!h.restricted?l`<ha-icon class="lock" icon="mdi:dialpad" title=${i.hasCode}></ha-icon>`:c}
    ${h.private||h.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
    ${e.continuesAfter?l`<span class="cont">›</span>`:c}
  </span>`;return h.restricted?l`<div class=${Oe(Tt)} style=${oe(Rt)}>
      <div class="chip-main" title=${X}>
        <span class="sr-only">${X}</span>
        ${Pt}
      </div>
    </div>`:l`<div
    class=${Oe(Tt)}
    style=${oe(Rt)}
    data-parcel-id=${h.id}
    data-parcels=${s.map(Y=>Y.id).join(" ")}
    data-riders=${d.length?d.map(Y=>Y.id).join(" "):c}
  >
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${X}
      title=${X}
      @click=${Y=>e.onOpen(t,Y.currentTarget)}
    >
      ${Pt}
    </button>
    ${s.map(Y=>{let Ie=vc(Y,f,a);return l`${Y.auto_merged?wc(Y,Ie,e):c}${Y.inferred?kc(Y,Ie,e):c}${Y.awaiting_number&&!Y.restricted?xc(Y,Ie,e):c}`})}
  </div>`}function ni(t){return`.chip[data-return-id="${CSS.escape(t)}"] button.chip-main`}function Ir(t,e){let r=Ea(t,e.locale,e.today),n=he(t),s={chip:!0,return:!0,done:je(t,e.today)},a={...e.position,"--chip-color":xa},o=l`<span class="chip-row" aria-hidden=${t.restricted?"true":c}>
    <ha-icon class="ret-icon" icon=${_t}></ha-icon>
    <span class="chip-text">
      <span class="chip-title">${ve(t)}</span>
      <span class="chip-line">
        <span class="chip-meta">${Pa(t,e.today)}</span>
      </span>
      <span class="chip-items">${n??ri}</span>
    </span>
    ${t.private||t.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
  </span>`;return t.restricted?l`<div class=${Oe(s)} style=${oe(a)}>
      <div class="chip-main" title=${r}>
        <span class="sr-only">${r}</span>
        ${o}
      </div>
    </div>`:l`<div class=${Oe(s)} style=${oe(a)} data-return-id=${t.id}>
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${r}
      title=${r}
      @click=${d=>e.onOpen(t,d.currentTarget)}
    >
      ${o}
    </button>
  </div>`}function Ro(t,e){return e&&!t.restricted&&!t.archived&&re(t)&&D(t)===null}function Dr(t){return typeof t=="number"&&Number.isInteger(t)&&t>0?t:0}function ii(t){let e=t!==null&&typeof t=="object"?t:{};return{read:Dr(e.read),queued:Dr(e.queued),gone:Dr(e.gone),failed:Dr(e.failed)}}function Fr(t,e,r){return t<=0?null:t===1?e:p(r,{count:t})}function Po(t,e){if(t.read+t.gone+t.failed===0)return i.checkAgainNoEmails;let r=[Fr(t.read,i.checkAgainReadOne,i.checkAgainReadMany),Fr(t.gone,i.checkAgainGoneOne,i.checkAgainGoneMany),Fr(t.failed,i.checkAgainFailedOne,i.checkAgainFailedMany)];return t.queued>0?r.push(Fr(t.queued,i.checkAgainQueuedOne,i.checkAgainQueuedMany),e.mode==="suggest"?i.checkAgainSuggest:i.checkAgainAuto):t.read>0&&r.push(e.enabled?i.checkAgainNothingForAi:i.checkAgainAiOff),r.filter(n=>n!==null).join(" ")}function A(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)}function v(t){return typeof t=="string"?t:null}function E(t){return typeof t=="string"?t:""}function V(t){return Array.isArray(t)?t.filter(e=>typeof e=="string"):[]}function S(t){return typeof t=="string"&&t!==""?t:null}function ce(t){return Number.isSafeInteger(t)&&t>0?t:0}function Pc(t){return typeof t=="number"&&Number.isFinite(t)&&t>=0?t:null}function Z(t,e){if(!Array.isArray(t))return[];let r=[];for(let n of t){let s=e(n);s!==null&&r.push(s)}return r}function Ec(t){if(!A(t))return null;let e=U(t.url);return e?{url:e,order:v(t.order)}:null}function Ac(t){return t==="shop"||t==="return"||t==="shipment"||t==="quiet"?t:null}function Cc(t){return aa.includes(t)?t:null}function Ve(t){return ne(t)?t:null}function Kt(t){return t==="ai"||t==="manual"||t==="seventeentrack"||t==="parcelapp"?t:"parser"}function Mc(t){return typeof t=="string"&&t?Kt(t):null}function Lc(t){return!A(t)||!S(t.origin)?null:{origin:E(t.origin),at:E(t.at),reason:E(t.reason),parts:Co(t.parts)}}function Co(t){return Array.isArray(t)?t.map(e=>V(e)).filter(e=>e.length>0):[]}function Oc(t){return!A(t)||typeof t.parcels!="number"||t.parcels<1?null:{at:E(t.at),parcels:Math.floor(t.parcels),parts:Co(t.parts)}}function Nc(t){if(!A(t))return null;let e=S(t.delivered);return e?{delivered:e,timeless:t.timeless===!0,place:S(t.place)}:null}function si(t){return Number.isSafeInteger(t)&&t>=0?t:null}function Ic(t){return!A(t)||!xr.includes(t.reason)?null:{reason:t.reason,expected:Ve(t.expected),since:t.since===!0,days:si(t.days),last_news:S(t.last_news),window_start:S(t.window_start),window_end:S(t.window_end),at:S(t.at)}}function Dc(t){if(!A(t))return null;let e=Ve(t.start),r=Ve(t.end),n=si(t.low),s=si(t.high),a=t.basis==="shipped"||t.basis==="ordered"?t.basis:null,o=t.scope==="shop_carrier"||t.scope==="carrier"||t.scope==="shop"?t.scope:null;return!e||!r||r<e||n===null||s===null||n>s||!a||!o?null:{start:e,end:r,low:n,high:s,samples:ce(t.samples),basis:a,scope:o}}function Fc(t){if(!A(t))return null;let e=Ve(t.last_day);return e?{last_day:e,typical:t.typical===!0,report:t.report===!0}:null}function Hc(t){if(!A(t))return null;let e=S(t.name);return e?{name:e,source:t.source==="seventeentrack"||t.source==="parcelapp"?t.source:"email",carrier:t.carrier===!0,count:Math.max(1,ce(t.count))}:null}var Uc=/^\d{1,7}(?:\.\d{1,2})?$/,Bc=/^[A-Z]{3}$/;function zc(t){if(!A(t))return null;let e=typeof t.amount=="string"&&Uc.test(t.amount)?t.amount:null;return{payment:t.payment===!0,amount:e,currency:e&&typeof t.currency=="string"&&Bc.test(t.currency)?t.currency:null,pay_by:Ve(t.pay_by),pay_by_typical:t.pay_by_typical===!0,settled:t.settled===!0,nothing_due:t.settled===!0&&t.nothing_due===!0,settled_at:t.settled===!0?v(t.settled_at):null}}function Hr(t){if(!A(t))return null;let e=S(t.id);return e?{id:e,merchant:v(t.merchant),seller:v(t.seller),name:v(t.name),carried_orders:ce(t.carried_orders),rides_with:V(t.rides_with),order_label:v(t.order_label),carrier:v(t.carrier),carrier_name:v(t.carrier_name),tracking_number:v(t.tracking_number),tracking_url:v(t.tracking_url),manage_url:U(t.manage_url),live_url:U(t.live_url),order_links:Z(t.order_links,Ec),status:E(t.status),status_time:v(t.status_time),status_undated:t.status_undated===!0,status_timeless:t.status_timeless===!0,eta_start:v(t.eta_start),eta_end:v(t.eta_end),window_start:v(t.window_start),window_end:v(t.window_end),eta_source:Mc(t.eta_source),delivered_at:v(t.delivered_at),delivered_undated:t.delivered_undated===!0,delivered_timeless:t.delivered_timeless===!0,status_reported:t.status_reported===!0,next_attempt:Ve(t.next_attempt),waiting:t.waiting===!0,available_from:Ve(t.available_from),collect_by:Ve(t.collect_by),collect_by_typical:t.collect_by_typical===!0,collect_soon:t.collect_soon===!0,pickup_map_url:U(t.pickup_map_url),bring_id:t.bring_id===!0,customs:zc(t.customs),pay_url:U(t.pay_url),left_at:Cc(t.left_at),inferred:t.inferred===!0,inferred_reason:Ac(t.inferred_reason),delivered_by_hand:t.delivered_by_hand===!0,delivered_by_shop:v(t.delivered_by_shop)||null,pickup_point:v(t.pickup_point),pickup_code:v(t.pickup_code),has_code:t.has_code===!0,order_numbers:V(t.order_numbers),references:V(t.references),items:V(t.items),private:t.private===!0,owners:V(t.owners),source:Kt(t.source),ai:t.ai===!0,ai_filled:t.ai_filled===!0,auto_merged:Lc(t.auto_merged),hand_merged:Oc(t.hand_merged),provisional:t.provisional===!0,archived:t.archived===!0,not_mine:t.not_mine===!0,origins:V(t.origins),shipment_group:S(t.shipment_group),restricted:t.restricted===!0,senders:Z(t.senders,Hc),ordered_at:S(t.ordered_at),shipped_at:S(t.shipped_at),amazon_tracking:Nc(t.amazon_tracking),awaiting_number:t.awaiting_number===!0,order_link:U(t.order_link),attention:Z(t.attention,Ic),estimate:Dc(t.estimate),return_window:Fc(t.return_window),return_reminder:t.return_reminder===!0,home_event_at:S(t.home_event_at),translated:typeof t.translated=="number"&&t.translated>0?Math.floor(t.translated):0,recipient:Eo(t.recipient),recipient_automatic:t.recipient_automatic===!0,recipient_answerable:t.recipient_answerable===!0,recipient_question:Eo(t.recipient_question)}:null}function Eo(t){return typeof t=="string"&&/^person\.[a-z0-9_]+$/.test(t)?t:null}function Wc(t){return A(t)?{kind:E(t.kind),merchant:v(t.merchant),carrier:v(t.carrier),tracking_numbers:V(t.tracking_numbers),order_numbers:V(t.order_numbers),eta_start:v(t.eta_start),eta_end:v(t.eta_end),window_start:v(t.window_start),window_end:v(t.window_end),pickup_point:v(t.pickup_point),pickup_code:v(t.pickup_code),items:V(t.items),amazon_shipment_id:v(t.amazon_shipment_id),reference:v(t.reference)}:null}function jc(t){if(!A(t))return null;let e=S(t.id);return e?{id:e,created:E(t.created),received:v(t.received),sender:E(t.sender),sender_domain:E(t.sender_domain),sender_org:E(t.sender_org),subject:E(t.subject),mailbox_owner:v(t.mailbox_owner),reason:E(t.reason),authenticated:t.authenticated===!0,trusted_sender:t.trusted_sender===!0,known_sender:t.known_sender===!0,free_mail:t.free_mail===!0,checks:Kc(t.checks),fill:t.fill===!0,errors:Ao(t.errors),notes:Ao(t.notes),source:t.source==="ai"?"ai":"parser",suggestion:Wc(t.suggestion)}:null}var qc=/^[a-z0-9_]{1,40}$/;function Ao(t){if(!Array.isArray(t))return[];let e=t.filter(r=>typeof r=="string"&&qc.test(r));return[...new Set(e)]}function Kc(t){if(!A(t))return null;let e=ce(t.headers),r=t.used;return{headers:e,servers:Array.isArray(t.servers)?t.servers.map(n=>typeof n=="string"?n:""):[],used:Number.isSafeInteger(r)&&r>=0&&r<e?r:null,dkim:E(t.dkim),dmarc:E(t.dmarc),spf:E(t.spf),originals:ce(t.originals)}}function Gc(t){if(!A(t))return null;let e=S(t.id);return e?{id:e,created:E(t.created),received:v(t.received),sender:E(t.sender),sender_domain:E(t.sender_domain),subject:E(t.subject),removed:t.removed===!0}:null}function Vc(t){if(!A(t))return null;let e=S(t.id),r=Hr(t.parcel),n=Z(t.candidates,Hr);return!e||!r||!n.length?null:{id:e,reason:E(t.reason),merchant:v(t.merchant),day:ne(t.day)?t.day:null,parcel:r,candidates:n}}function Yc(t){return t==="suggest"||t==="auto"?t:"off"}function Qc(t,e=Date.now()){let r=A(t)?t:{},n=S(r.time_zone)??"UTC",s=ne(r.today)?r.today:P(new Date(e).toISOString(),n)??"1970-01-01";return{user_is_admin:r.user_is_admin===!0,ai_enabled:r.ai_enabled===!0,ai_mode:Yc(r.ai_mode),ai_queue:ce(r.ai_queue),ai_queue_seconds:Pc(r.ai_queue_seconds),dashboard_url:E(r.dashboard_url),seventeentrack:r.seventeentrack===!0,time_zone:n,today:s}}function Zc(t){let e=A(t)?t:{};return{count:ce(e.count),senders:V(e.senders).filter(Boolean),unnamed:ce(e.unnamed),newest:v(e.newest)}}function Mo(t){let e=A(t)?t:{};return{read:ce(e.read),failed:ce(e.failed),gone:ce(e.gone)}}function Jc(t){if(!A(t))return null;let e=S(t.domain);return e?{domain:e,updated:v(t.updated)}:null}function Lo(t){let e=A(t)?t:{};return{domain:E(e.domain),rechecking:ce(e.rechecking)}}function Oo(t,e=Date.now()){let r=A(t)?t:{};return{parcels:Z(r.parcels,Hr),returns:Z(r.returns,tu),review:Z(r.review,jc),merge_suggestions:Z(r.merge_suggestions,Vc),filtered:Z(r.filtered,Gc),ignored_senders:Z(r.ignored_senders,Jc),unread_emails:Zc(r.unread_emails),settings:Qc(r.settings,e)}}function Xc(t){return t==="email"||t==="next_working_day"||t==="assumed"?t:null}function eu(t){return A(t)?{time:v(t.time),label:E(t.label),source:Kt(t.source)}:null}function tu(t){if(!A(t))return null;let e=S(t.id);return!e||!ne(t.day)?null:{id:e,merchant:v(t.merchant),carrier:v(t.carrier),carrier_name:v(t.carrier_name),tracking_number:v(t.tracking_number),tracking_url:v(t.tracking_url),day:t.day,pickup:ne(t.pickup)?t.pickup:null,pickup_rule:Xc(t.pickup_rule),started:v(t.started),received:t.received===!0,picked_up:v(t.picked_up),order_numbers:V(t.order_numbers),items:V(t.items),parcel_ids:V(t.parcel_ids),emails:Z(t.emails,eu),private:t.private===!0,owners:V(t.owners),archived:t.archived===!0,restricted:t.restricted===!0}}function ru(t){return t==="inferred"||t==="inferred_return"||t==="inferred_shipment"||t==="quiet"||t==="home"?t:Kt(t)}function nu(t){if(!A(t))return null;let e={time:E(t.time),status:E(t.status),source:ru(t.source),label:E(t.label),translated:typeof t.translated=="string"&&t.translated.trim()?t.translated:null,undated:t.undated===!0,timeless:t.timeless===!0};if(t.status!=="home")return e;let r=sa.find(n=>n===t.home);return r?{...e,source:"home",label:"",translated:null,undated:!1,timeless:!1,home:r}:null}function iu(t){return A(t)?{id:E(t.id),merchant:v(t.merchant),number:E(t.number),placed_at:v(t.placed_at),parcel_ids:V(t.parcel_ids)}:null}function su(t){if(!Array.isArray(t)||t.length!==2)return null;let[e,r]=t.map(ce);return e&&r&&e<=r?[e,r]:null}function au(t){if(!A(t))return null;let e=S(t.id);return e?{id:e,label:E(t.label),source:Kt(t.source),sender_name:S(t.sender_name),name:S(t.name),time:v(t.time),status:S(t.status),kind:S(t.kind),event_time:S(t.event_time),undated:t.undated===!0,timeless:t.timeless===!0,dayless:t.dayless===!0,eta_start:ne(t.eta_start)?t.eta_start:null,eta_end:ne(t.eta_end)?t.eta_end:null,window_start:S(t.window_start),window_end:S(t.window_end),carrier:S(t.carrier),carrier_name:S(t.carrier_name),tracking_number:S(t.tracking_number),reference:S(t.reference),merchant:S(t.merchant),sent_by:S(t.sent_by),seller:S(t.seller),order_numbers:V(t.order_numbers),items:V(t.items),pickup_point:S(t.pickup_point),shipment:su(t.shipment),email:t.email===!0,email_url:U(t.email_url),edits:t.edits===!0,part_of:S(t.part_of),split_blocked:S(t.split_blocked)}:null}function No(t){if(!A(t))return null;let e=Hr(t.parcel);return e?{parcel:e,timeline:Z(t.timeline,nu),orders:Z(t.orders,iu),origins:Z(t.origins,au),contradicted:Z(t.contradicted,S),elsewhere:Z(t.elsewhere,S),merged_items_differ:t.merged_items_differ===!0}:null}var ou=6e4;function Ye(t){let e=t?.trim();return e||null}function lu(t,e){let r=[t,...e],n=r.find(u=>u.status||u.kind)??t,s=r.find(u=>u.eta_start||u.window_start||u.window_end)??t,a=r.find(u=>u.carrier||u.carrier_name)??t,o=u=>r.find(h=>h[u]!==null&&h[u]!=="")?.[u]??t[u],d=u=>[...new Set(r.flatMap(h=>h[u]))];return{...t,status:n.status,kind:n.kind,event_time:n.event_time,undated:n.undated,timeless:n.timeless,dayless:n.dayless,eta_start:s.eta_start,eta_end:s.eta_end,window_start:s.window_start,window_end:s.window_end,carrier:a.carrier,carrier_name:a.carrier_name,tracking_number:o("tracking_number"),reference:o("reference"),merchant:o("merchant"),sent_by:o("sent_by"),seller:o("seller"),pickup_point:o("pickup_point"),shipment:o("shipment"),name:o("name"),order_numbers:d("order_numbers"),items:d("items")}}function du(t){return t.edits?i.originEdits:t.email?Ye(t.sender_name)??Ye(t.label)??i.originEmail:Ye(t.label)??We(t.source)}function cu(t,e){let r=[],s=(t.kind&&t.kind!=="unknown"&&t.kind!=="not_parcel"?ze(t.kind):"")||(t.status?de(t.status):"");if(s){r.push(s);let o=t.event_time?z(t.event_time):null,d=t.time?z(t.time):null;t.undated?r.push(t.timeless&&le(t.event_time,e)||i.dateNotKnownInline):o!==null&&(d===null||Math.abs(o-d)>=ou)&&r.push(_e(t.event_time,e))}if(t.eta_start){let o=M(t.eta_start,t.eta_end??t.eta_start,e);r.push(p(i.expectedOn,{date:o}))}let a=K(t.window_start,t.window_end,e);return a&&r.push(a),r.join(" \xB7 ")}function uu(t){let e=[],r=Ye(t.sent_by),n=Ye(t.merchant);r&&e.push(p(i.factSentBy,{name:r})),n&&n!==r&&e.push(p(i.factShop,{name:n}));let s=Ye(t.seller);s&&e.push(p(i.factSeller,{name:s}));for(let f of t.order_numbers){let m=G(f);m&&e.push(p(i.orderTail,{tail:m}))}if(t.shipment){let[f,m]=t.shipment;e.push(p(i.factShipment,{n:String(f),total:String(m)}))}let a=T(t),o=G(t.tracking_number);a&&o?e.push(p(i.factCarrierNumber,{carrier:a,tail:o})):a?e.push(a):o&&e.push(p(i.numberTail,{tail:o}));let d=G(t.reference);d&&e.push(p(i.factReference,{tail:d}));let u=Ye(t.pickup_point);u&&e.push(p(i.factPickup,{place:u}));let h=Ye(t.name);return h&&e.push(p(i.factName,{name:h})),e}function ai(t,e){let r=t.filter(d=>e.includes(d.id)),n=r.flatMap(d=>d.items).find(d=>d.trim()!==""),s=G(r.flatMap(d=>d.order_numbers)[0]),a=[n?.trim(),s?p(i.orderTail,{tail:s}):null].filter(d=>!!d);if(a.length)return a.join(" \xB7 ");let o=G(r.map(d=>d.tracking_number).find(d=>d));return o?p(i.numberTail,{tail:o}):i.mergePartUnknown}function Io(t,e){let r=new Set(t.map(a=>a.id)),n=new Map;for(let a of t)a.part_of&&a.part_of!==a.id&&r.has(a.part_of)&&n.set(a.part_of,[...n.get(a.part_of)??[],a]);let s=[];for(let a of t){if(a.part_of&&a.part_of!==a.id&&r.has(a.part_of))continue;let o=n.get(a.id)??[],d=lu(a,o),u=du(d),h=null;a.source==="ai"?h="all":o.length&&(h="part"),s.push({ids:[a.id,...o.map(f=>f.id)],lead:a.id,header:u,when:_e(a.time,e),said:cu(d,e),facts:uu(d),items:d.items.filter(f=>f.trim()),ai:h,email:a.email,emailUrl:a.email_url,edits:a.edits,splitBlocked:a.split_blocked,sender:`${a.email?"email":a.source}:${u}`})}return s}function Do(t){let e=new Map,r=new Map;for(let a of t){if(!a.email||a.edits)continue;let o=e.get(a.sender),d=[...a.facts,...a.items.map(u=>`\0${u}`)];o&&d.every(u=>o.has(u))&&r.set(a.sender,[...r.get(a.sender)??[],a]),e.set(a.sender,new Set([...o??[],...d]))}let n=new Map;for(let a of r.values())if(a.length>=2)for(let o of a)n.set(o.lead,a);let s=[];for(let a of t){let o=n.get(a.lead);if(!o){s.push({type:"row",row:a});continue}let d=o[o.length-1];d.lead===a.lead&&s.push({type:"repeats",key:d.lead,header:a.header,rows:o,latest:d})}return s}function Fo(t){let e=t.every(r=>r.email)?i.originsTitle:i.originsAndUpdatesTitle;return p(e,{count:String(t.length)})}function Ho(t,e){let r=new Set(e);return t.filter(n=>r.has(n.lead)).flatMap(n=>n.ids)}function Uo(t){switch(t){case null:return null;case"nothing_left":return i.splitBlockedNothingLeft;case"shared_number":case"shared_shipment":return i.splitBlockedShared;default:return i.splitBlockedOther}}function Bo(t,e,r){let n=t.parcels[0];return t.review!==null?{notice:"review",follow:null,show:null}:t.parcels.includes(e)?{notice:"restored",follow:null,show:null}:n===void 0?{notice:"noParcel",follow:null,show:null}:r?{notice:"restored",follow:n,show:null}:{notice:"elsewhere",follow:null,show:n}}function zo(t){return!t.restricted&&(!t.private||t.owners.length>0)}function pu(t,e,r){let n=Number(t);if(!t||!Number.isFinite(n))return null;if(!e)return t;try{return new Intl.NumberFormat(r.language,{style:"currency",currency:e}).format(n)}catch{return`${t} ${e}`}}function oi(t,e){let r=Dt(t);if(r)return r;if(!t.payment)return i.customsHeld;let n=pu(t.amount,t.currency,e),s=t.pay_by?`${$(t.pay_by,e,se)}${t.pay_by_typical?` (${i.typical})`:""}`:null;return n&&s?p(i.customsPayAmountBy,{amount:n,date:s}):n?p(i.customsPayAmount,{amount:n}):s?p(i.customsPayBy,{date:s}):i.customsPay}function Wo(t){return[...t.replace(/\s+/g,"")].join(" ")}function jo(t){let e=T(t);return e?p(i.payThrough,{carrier:e}):i.payThroughCarrier}function hu(t,e){let r=K(t.window_start,t.window_end,e);if(t.customs)return oi(t.customs,e);if(t.status==="delivered"&&t.delivered_at&&!t.delivered_undated)return`${de(t.status)} \xB7 ${I(t.delivered_at,e)}`;if(be(t))return`${i.waitingForPickup} \xB7 ${i.afterMissedDelivery}`;let n=D(t);if(t.status==="out_for_delivery"||gt(t)||!n)return r?`${de(t.status)} \xB7 ${r}`:de(t.status);let s=p(i.shareExpected,{date:M(n.start,n.end,e,se)});return r?`${s} \xB7 ${r}`:s}function qo(t,e,r,n=""){let s=x(t),a=T(t),o=[a&&a!==s?`${s} \xB7 ${a}`:s,hu(t,r)];t.pickup_point&&o.push(p(i.shareAt,{place:t.pickup_point}));let d=An(t,n);if(d&&o.push(p(i.shareCollectFrom,{date:$(d,r,se)})),t.collect_by){let h=$(t.collect_by,r,se);o.push(p(i.shareCollectBy,{date:t.collect_by_typical?`${h} (${i.typical})`:h}))}let u=t.tracking_number?.trim();return e.number&&u&&o.push(`${i.trackingNumber}: ${u}`),e.code?.trim()&&o.push(`${i.pickupCode}: ${e.code.trim()}`),o.join(`
`)}function Ko(t,e){let r=t.merchant?.trim()||null,n=t.order_numbers.filter(f=>f.trim()).join(", "),s;n&&r?s=p(i.notReceivedOrder,{orders:n,shop:r}):n?s=p(i.notReceivedOrderNoShop,{orders:n}):s=r?p(i.notReceivedShop,{shop:r}):i.notReceivedParcel;let a="";t.delivered_at&&!t.delivered_undated&&(a=p(i.notReceivedWhen,{when:I(t.delivered_at,e)}));let o=kr(t.left_at);o&&(a+=p(i.notReceivedLeft,{where:o}));let d=[i.notReceivedHello,"",p(i.notReceivedSays,{what:s,when:a})],u=T(t),h=t.tracking_number?.trim();return(u||h)&&d.push(""),u&&d.push(p(i.notReceivedCarrier,{carrier:u})),h&&d.push(p(i.notReceivedNumber,{number:h})),d.push("",i.notReceivedAsk),d.join(`
`)}var mu=600,Ur="status-title",li="[data-undo-merge]",di="[data-undo-hand-merge]",ci="riding-title",ui="possible-title";function fu(t){return`${t.suggestionId}
${t.parcel.id}`}async function Go(t,e){try{if(navigator.clipboard?.writeText)return await navigator.clipboard.writeText(t),!0}catch{}e?.focus(),e?.select();try{return document.execCommand("copy")}catch{return!1}}var gu={restored:i.restoredNotice,elsewhere:i.restoredElsewhereNotice,review:i.restoredReviewNotice,noParcel:i.restoredNoParcelNotice},Vo={eta_start:"",eta_end:"",window_start:"",window_end:""},_u=6;function bu(t){return t.map((e,r)=>({entry:e,index:r,time:z(e.time)??-1/0})).sort((e,r)=>r.time-e.time||r.index-e.index).map(({entry:e})=>e)}function yu(t,e){let r=[],n=new Map;for(let s of bu(t)){if(!s.home){n=new Map,r.push(s);continue}let a=`${s.home} ${Ws(s.time,e)}`,o=n.get(a);if(o)o.count+=1,o.first=s.time;else{let d={home:s.home,count:1,first:s.time,last:s.time};n.set(a,d),r.push(d)}}return r}function pi(t){let e=t.auto_merged;return e?JSON.stringify([t.id,e.origin,e.at]):null}function hi(t){let e=t.hand_merged;return e?JSON.stringify(["hand",t.id,e.at,e.parcels]):null}var mi=class extends q{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_parcelId:{state:!0},_details:{state:!0},_loading:{state:!0},_loadError:{state:!0},_loadPrivate:{state:!0},_mode:{state:!0},_copyState:{state:!0},_shareNumber:{state:!0},_shareCode:{state:!0},_shareState:{state:!0},_dateForm:{state:!0},_formError:{state:!0},_numberForm:{state:!0},_numberError:{state:!0},_mergeTarget:{state:!0},_mergeQuery:{state:!0},_mergeOlder:{state:!0},_mergeHint:{state:!0},_mergeAsk:{state:!0},_splitSelection:{state:!0},_pendingPrivate:{state:!0},_pendingReminder:{state:!0},_checking:{state:!0},_checkStatus:{state:!0},_originsOpen:{state:!0},_originals:{state:!0},_openFolds:{state:!0},_originNotice:{state:!0},_settledMerge:{state:!0},_partsGone:{state:!0}};static styles=[N,Q,R`
      .alert-buttons {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 8px;
      }
      .merge-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        min-width: 0;
        margin: 8px 0 0;
        padding: 0;
        border: 0;
      }
      .merge-option {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        cursor: pointer;
      }
      .merge-option:has(input:checked) {
        border-color: var(--primary-color, #03a9f4);
        box-shadow: inset 0 0 0 1px var(--primary-color, #03a9f4);
      }
      .merge-option input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
        accent-color: var(--primary-color, #03a9f4);
      }
      .merge-lines {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .merge-line {
        overflow-wrap: anywhere;
      }
      .merge-line.items {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .merge-hint {
        color: var(--error-color, #db4437);
      }
      .merge-line.ruled-out {
        display: flex;
        align-items: flex-start;
        gap: 4px;
        color: var(--error-color, #db4437);
        --mdc-icon-size: 16px;
      }
      .possible-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .possible-list + .hint {
        margin-top: 12px;
      }
      .possible-item {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .possible-item .merge-lines {
        flex: 1 1 12rem;
      }
      .possible-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }
      .facts {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 8px 0 0;
      }
      .facts > div {
        display: grid;
        grid-template-columns: minmax(6rem, 32%) minmax(0, 1fr);
        gap: 12px;
        align-items: baseline;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .link {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-inline-start: 8px;
        --mdc-icon-size: 16px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .copy-row input {
        flex: 1 1 12rem;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty {
        display: none;
      }
      .counter {
        text-align: center;
        padding: 8px 0 16px;
      }
      .counter p {
        margin: 4px 0;
      }
      .counter-code {
        font-size: 3rem;
        font-weight: 600;
        letter-spacing: 0.15em;
        font-variant-numeric: tabular-nums;
        font-family: var(--code-font-family, monospace);
        overflow-wrap: anywhere;
        user-select: all;
      }
      .share-text {
        display: block;
        width: 100%;
        box-sizing: border-box;
        margin-top: 12px;
        font: inherit;
        resize: vertical;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .switch-row {
        margin-top: 12px;
      }
      .origins > summary {
        cursor: pointer;
      }
      .recipient-hint {
        display: block;
        margin-top: 2px;
      }
      .origins > .hint {
        margin-bottom: 8px;
      }
      .origin-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .origin-list .origin-list {
        margin-top: 6px;
      }
      .origin {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        font-size: 0.875rem;
      }
      .origin .row-actions {
        margin-top: 6px;
      }
      .origin-line {
        overflow-wrap: anywhere;
      }
      .origin-items {
        margin: 2px 0 0;
        padding-inline-start: 18px;
        overflow-wrap: anywhere;
      }
      span.origin-items {
        display: flex;
        flex-direction: column;
        padding-inline-start: 0;
      }
      .fold-toggle {
        display: inline-flex;
        align-items: center;
        gap: 2px;
        padding-inline-start: 0;
        text-align: start;
        --mdc-icon-size: 18px;
      }
      .split-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
      }
      .split-row {
        align-items: flex-start;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .split-row input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
      }
      .origin-body {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .timeline {
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .timeline li {
        position: relative;
        padding: 0 0 12px 22px;
      }
      .timeline li::before {
        content: "";
        position: absolute;
        inset-inline-start: 5px;
        top: 14px;
        bottom: 0;
        border-inline-start: 2px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .timeline li:last-child::before {
        display: none;
      }
      .timeline .dot {
        position: absolute;
        inset-inline-start: 0;
        top: 4px;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        background: var(--dot-color);
      }
      .timeline .entry-title {
        font-weight: 500;
      }
      .timeline .entry-meta {
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
      }
      .timeline li.note {
        padding-bottom: 8px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .timeline li.note .entry-title {
        font-weight: 400;
      }
      .timeline li.note .entry-meta {
        font-size: 0.75rem;
      }
      .timeline li.note .dot {
        top: 5px;
        inset-inline-start: 2px;
        width: 8px;
        height: 8px;
      }
      fieldset {
        margin: 0;
        padding: 0;
        border: none;
      }
      legend {
        margin-bottom: 8px;
        padding: 0;
      }
    `];_mergeAskedAt=0;_request=0;_checkRun=0;_loadedKey="";_rowsCache=null;constructor(){super(),this.snapshot=null,this.locale=pe(void 0),this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._loadPrivate=!1,this._mode="view",this._copyState="idle",this._shareNumber=!0,this._shareCode=!1,this._shareState="idle",this._dateForm=Vo,this._formError=null,this._numberForm="",this._numberError=null,this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._mergeAsk=!1,this._splitSelection=[],this._pendingPrivate=null,this._pendingReminder=null,this._checking=!1,this._checkStatus=null,this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null,this._partsGone=new Set,this._originals=new Set}async open(e,r=null,n={}){this._parcelId=e,this._details=null,this._loadError=null,this._loadPrivate=!1,this._mode=n.mode==="number"&&this._parcel?.restricted!==!0?"number":"view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins(),this._load(),await this.showDialog(r),this.isOpen&&this._mode==="number"&&this.focusInDialog("[data-first]")}_switchTo(e,r="[data-current-package]"){this._busy||e===this._parcelId||(this._show(e),this.focusAfterRender(r,"[data-autofocus]"))}_follow(e){this._show(e),this.planFocus([`#${Ur}`])}_show(e){this._parcelId=e,this._details=null,this._loadError=null,this._loadPrivate=!1,this._error=null,this._mode="view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkStatus=null,this._resetOrigins(),this._load()}_resetNumber(){this._numberForm="",this._numberError=null}_resetOrigins(){this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null,this._partsGone=new Set,this._originals=new Set}dialogClosed(){this._request+=1,this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._loadPrivate=!1,this._mode="view",this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins()}canLightDismiss(){return this._mode==="view"&&!this._busy}willUpdate(e){if(super.willUpdate(e),!e.has("snapshot")||!this.isOpen||!this.snapshot)return;this._pendingPrivate=null,this._pendingReminder=null;let r=this.snapshot.parcels.find(n=>n.id===this._parcelId);if(!r&&this._parcelId!==null){let n=e.get("snapshot")?.parcels??[],s=ka(n,this.snapshot.parcels,this._parcelId);s&&this._follow(s.id);return}r&&JSON.stringify(r)!==this._loadedKey&&this._load()}get _parcel(){let e=this._parcelId;return e===null?null:this.snapshot?this.snapshot.parcels.find(r=>r.id===e)??null:this._details?.parcel??null}async _load(){let e=this.hass,r=this._parcelId;if(!e||r===null)return;let n=++this._request,s=this.snapshot?.parcels.find(a=>a.id===r);if(this._loadedKey=s?JSON.stringify(s):"",s?.restricted){this._loading=!1,this._loadError=null,this._loadPrivate=!0;return}this._loading=!0,this._loadError=null,this._loadPrivate=!1;try{let a=await L(e,"get",{parcel_id:r});if(n!==this._request)return;let o=No(a);if(!o)throw new Error(i.unknownError);this._details=o}catch(a){n===this._request&&(this._loadError=B(a),this._loadPrivate=ks(a))}finally{n===this._request&&(this._loading=!1)}}renderContent(){let e=this._parcel;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?x(e):i.details}
          </h2>
          ${e?this._renderBadges(e):c}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">${this._renderBody(e)}</div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      ${this._mode==="view"?this._renderStatus():c}
      ${e&&!e.restricted?this._renderActions(e):c}
    `}_renderStatus(){let e=this._originNotice,r=this._busy?"true":"false";return l`<div class="dialog-status" role="status">
      ${e?l`<div class="alert" data-origin-notice tabindex="-1">
            <ha-icon icon="mdi:email-check-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.text}</span>
            ${e.show?l`<button
                  type="button"
                  class="btn"
                  aria-label=${i.showOtherParcelLabel}
                  aria-disabled=${r}
                  @click=${()=>this._showParcel(e.show)}
                >
                  ${i.showOtherParcel}
                </button>`:c}
            ${e.undo?l`<button type="button" class="btn" aria-disabled=${r} @click=${e.undo}>
                  ${i.undo}
                </button>`:c}
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissOriginNotice}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
      ${this._checkStatus?l`<div class="alert">
            <ha-icon icon="mdi:email-sync-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._checkStatus}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissCheckStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}_renderBadges(e){let r=e.ai?i.aiBadgeLabel:i.aiFilledLabel;return l`<div class="dialog-badges">
      <span class="badge" style=${oe({"--badge-color":mt(Nt(e))})}>
        ${te(e)}
      </span>
      ${(e.ai||e.ai_filled)&&!e.restricted?l`<span class="badge ai" title=${r}>
            ${i.aiBadge}<span class="sr-only">, ${r}</span>
          </span>`:c}
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:c}
      ${e.provisional?l`<span class="badge info">${i.provisional}</span>`:c}
      ${this._returnsOf(e).length?l`<span class="badge return">
            <ha-icon icon=${_t} aria-hidden="true"></ha-icon>${i.returnBadge}
          </span>`:c}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:c}
    </div>`}_returnsOf(e){return e.restricted?[]:Aa(this.snapshot?.returns??[],e.id)}_renderBody(e){if(!e)return this._loadPrivate?l`<p class="empty" role="status">${i.parcelPrivate}</p>`:this.snapshot||!this._loading&&!this._loadError?l`<p class="empty">${i.notFound}</p>`:this._renderLoadState();switch(this._mode){case"date":return this._renderDateForm();case"number":return this._renderNumberForm();case"merge":return this._renderMerge(e);case"split":return this._renderSplit();case"archive":return l`<p>${i.archiveQuestion}</p>`;case"code":return this._renderCounter(e);case"share":return this._renderShare(e);case"help":return this._renderHelp(e);default:return this._renderView(e)}}_renderLoadState(){return this._loadPrivate?l`<p class="empty" role="status">${i.parcelPrivate}</p>`:this._loadError?l`<div class="alert error" role="alert">
        <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${p(i.detailsError,{message:this._loadError})}</span>
        <button type="button" class="btn" @click=${this._load}>${i.retry}</button>
      </div>`:l`<p class="empty" role="status">${i.loadingDetails}</p>`}_renderView(e){let r=e.restricted;return l`
      ${!r&&(e.ai||e.ai_filled)?l`<div class="alert">
            <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.ai?i.aiNotice:i.aiFilledNotice}</span>
            <button
              type="button"
              class="btn"
              aria-label=${e.ai?i.confirmLabel:i.confirmFilledLabel}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._confirm}
            >
              ${i.confirm}
            </button>
          </div>`:c}
      ${!r&&e.auto_merged?this._renderMergeNotice(e):c}
      ${!r&&e.auto_merged?this._renderMergeParts(e,e.auto_merged.parts,!1):c}
      ${!r&&e.hand_merged?this._renderHandMergeNotice(e):c}
      ${!r&&e.hand_merged?this._renderMergeParts(e,e.hand_merged.parts,!0):c}
      ${!r&&e.inferred?this._renderInferredNotice(e):c}
      ${!r&&e.delivered_by_hand?this._renderHandNotice(e):c}
      ${!r&&e.delivered_by_shop?this._renderShopNotice(e,e.delivered_by_shop):c}
      ${!r&&e.not_mine?this._renderNotMineNotice(e):c}
      ${!r&&e.awaiting_number?this._renderAwaitingNotice(e):c}
      ${!r&&e.attention.length?this._renderAttentionNotice(e):c}
      ${!r&&e.provisional?l`<p class="hint">${i.provisionalHint}</p>`:c}
      ${r?c:this._renderPossible(e)}
      ${r?c:this._renderRecipientQuestion(e)}
      ${this._renderFacts(e)}
      ${r?c:l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              .checked=${j(this._pendingPrivate??e.private)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._togglePrivate}
            />
            <span>${i.fieldPrivate}</span>
          </label>`}
      ${!r&&e.return_window?l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              data-return-reminder
              .checked=${j(this._pendingReminder??e.return_reminder)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._toggleReminder}
            />
            <span
              >${e.return_window.report?i.fieldReportReminder:i.fieldReturnReminder}</span
            >
          </label>`:c}
      ${r?c:this._renderOrigins()}
      <h3 class="section-title">${i.timeline}</h3>
      ${this._details?this._renderTimeline(this._details.timeline):this._renderLoadState()}
    `}get _rows(){let e=this._details;if(!e)return[];let r=this._rowsCache;if(r?.details===e&&r.locale===this.locale)return r.rows;let n=Io(e.origins,this.locale);return this._rowsCache={details:e,locale:this.locale,rows:n},n}get _splitRows(){return this._rows.filter(e=>!e.edits)}get _splitChosen(){let e=new Set(this._splitRows.map(r=>r.lead));return this._splitSelection.filter(r=>e.has(r))}_renderOrigins(){let e=this._rows;if(!e.length)return c;let r=this._splitRows.length>=2;return l`<details class="origins" .open=${this._originsOpen} @toggle=${this._onOriginsToggle}>
      <summary class="section-title" data-origins-summary>${Fo(e)}</summary>
      <p class="hint">${i.originsHint}</p>
      <ol class="origin-list">
        ${Do(e).map(n=>this._renderOriginEntry(n,r))}
      </ol>
    </details>`}_renderOriginEntry(e,r){if(e.type==="row")return l`<li class="origin" data-origin=${e.row.lead}>
        ${this._renderOriginBody(e.row,!1)}${this._renderRowActions(e.row,r)}
      </li>`;let n=this._openFolds.has(e.key),s=e.latest.said;return l`<li class="origin fold">
      <span class="origin-line">
        <button
          type="button"
          class="link-btn fold-toggle"
          aria-expanded=${n?"true":"false"}
          @click=${()=>this._toggleFold(e.key)}
        >
          <ha-icon icon=${n?"mdi:chevron-up":"mdi:chevron-down"} aria-hidden="true"></ha-icon>
          ${p(i.originRepeats,{count:String(e.rows.length),sender:e.header})}
        </button>
        ${s?l`<span class="muted">· ${p(i.originRepeatsLatest,{said:s})}</span>`:c}
      </span>
      ${n?l`<ol class="origin-list">
            ${e.rows.map(a=>l`<li class="origin" data-origin=${a.lead}>
                ${this._renderOriginBody(a,!1)}${this._renderRowActions(a,r)}
              </li>`)}
          </ol>`:c}
    </li>`}_renderOriginBody(e,r){let n=c;e.items.length&&r?n=l`<span class="origin-line origin-items">
        ${e.items.map(o=>l`<span class="origin-item">${o}</span>`)}
      </span>`:e.items.length&&(n=l`<ul class="origin-items" aria-label=${i.originItems}>
        ${e.items.map(o=>l`<li>${o}</li>`)}
      </ul>`);let s=e.ai==="all"?i.originAiAll:i.originAiPart,a=r?null:U(e.emailUrl);return l`<span class="origin-line">
        <strong>${e.header}</strong>${e.when?l`<span class="muted"> · ${e.when}</span>`:c}${e.ai?l`<span class="muted"> · ${s}</span>`:c}
      </span>
      ${e.said?l`<span class="origin-line">${e.said}</span>`:c}
      ${e.facts.length?l`<span class="origin-line muted">${e.facts.join(" \xB7 ")}</span>`:c}
      ${n}${a?l`<span class="origin-line"
            ><a
              class="link"
              href=${a}
              target="_blank"
              rel="noopener noreferrer"
              data-email-link
            >
              ${i.openEmail}<span class="sr-only"> ${i.opensInNewTab}</span>
              <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon></a
          ></span>`:c}`}_renderRowActions(e,r){let n=e.email&&this.snapshot?.settings.user_is_admin===!0;if(e.edits||!r&&!n)return c;let s=r?Uo(e.splitBlocked):null,a=this._busy?"true":"false",o=e.when?`${e.header} \xB7 ${e.when}`:e.header,d=c;return s?d=l`<span class="hint">${s}</span>`:r&&(d=l`<button
        type="button"
        class="btn"
        data-move
        aria-label=${p(i.moveToNewParcelLabel,{row:o})}
        aria-disabled=${a}
        @click=${()=>this._moveRow(e)}
      >
        ${i.moveToNewParcel}
      </button>`),l`<span class="row-actions">
      ${d}
      ${n?l`<button
            type="button"
            class="btn"
            data-test-email
            aria-label=${p(i.testEmailLabel,{row:o})}
            aria-haspopup="dialog"
            @click=${u=>this._testRow(e,u)}
          >
            ${i.testEmail}
          </button>`:c}
      ${n?l`<button
            type="button"
            class="btn"
            data-remove
            aria-label=${p(i.removeFromParcelsLabel,{row:o})}
            aria-disabled=${a}
            @click=${()=>this._removeRow(e)}
          >
            ${i.removeFromParcels}
          </button>`:c}
    </span>`}_renderPossible(e){let r=new Set(this._riding(e).map(h=>h.id)),n=this._matches(e).filter(h=>!r.has(h.parcel.id));if(!n.length)return c;let s=this.locale,a=this._busy?"true":"false",o=x(e),d=wa(n),u=h=>this._focusAfterAnswer(d.flatMap(f=>f.matches.map(m=>m.parcel.id)),h?.parcel.id??null,f=>`[data-possible="${CSS.escape(f)}"] button`,`#${ui}`);return l`<section class="possible" aria-labelledby=${ui}>
      <h3 class="section-title" id=${ui} tabindex="-1">${i.possibleMatches}</h3>
      ${H(d,h=>h.key,(h,f)=>{let m=`possible-hint-${f}`;return l`<p class="hint" id=${m}>${h.hint}</p>
          <ul class="possible-list" aria-labelledby=${m}>
            ${H(h.matches,fu,g=>{let y=Wt(g.parcel,s),w=Mr(g.reason)?ao(e,g.parcel):null;return l`<li class="possible-item" data-possible=${g.parcel.id}>
                ${this._renderCandidateLines(g.parcel,e.id)}
                ${Ht(e,g.parcel)?l`<p class="hint" data-makes-private>${i.mergeMakesPrivate}</p>`:c}
                <span class="possible-actions">
                  <button
                    type="button"
                    class="btn"
                    data-accept
                    aria-label=${w?p(i.mergeIntoBoxLabel,w):p(i.mergeSuggestedLabel,{candidate:y,title:o})}
                    aria-describedby=${m}
                    aria-disabled=${a}
                    @click=${()=>this._acceptPossible(g,u(g))}
                  >
                    ${i.mergeSuggested}
                  </button>
                  <button
                    type="button"
                    class="btn"
                    data-dismiss
                    aria-label=${w?p(i.notInBoxLabel,w):p(i.notThisOneLabel,{candidate:y,title:o})}
                    aria-describedby=${m}
                    aria-disabled=${a}
                    @click=${()=>this._dismissPossible(g,u(g))}
                  >
                    ${i.notThisOne}
                  </button>
                </span>
              </li>`})}
          </ul>
          ${Dn(h.matches)?l`<div class="row-actions">
                <button
                  type="button"
                  class="btn"
                  data-box-done
                  aria-label=${p(i.boxDoneLabel,{title:we(e)})}
                  aria-disabled=${a}
                  @click=${()=>this._boxDone(h.matches[0]?.suggestionId,u(null))}
                >
                  ${i.done}
                </button>
              </div>`:c}`})}
    </section>`}_boxDone(e,r){let n=this.hass;!n||e===void 0||this.runAction(()=>L(n,"suggestion/dismiss",{suggestion_id:e}),r)}_focusAfterAnswer(e,r,n,s){if(r===null)return()=>this._focusAfterUndo([li,di],!1);let a=e.indexOf(r),d=[...(a<0?[]:[...e.slice(a+1),...e.slice(0,a).reverse()]).filter(u=>u!==r).map(n),s,`#${Ur}`];return()=>{this.focusFirstAfterRender(d)}}_renderMergeNotice(e){let r=En(e.auto_merged?.reason),n=this._mergeWaits(e)?"true":"false",s=we(e),a=this._shownParts(e,e.auto_merged?.parts??[]).length>0,o=this._details?.parcel.id===e.id&&this._details.merged_items_differ,d=r?p(o?i.mergedNoticeItems:i.mergedNotice,{reason:r}):o?i.mergedNoticeNoReasonItems:i.mergedNoticeNoReason;return l`<div class="alert warning">
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow">${d}</span>
      <button
        type="button"
        class="btn"
        data-undo-merge
        aria-label=${a?p(i.undoAllMergeLabel,{box:s}):p(i.undoMergeLabel,{title:s})}
        aria-disabled=${n}
        @click=${this._undoMerge}
      >
        ${a?i.undoAll:i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.keepMergeLabel,{title:s})}
        aria-disabled=${n}
        @click=${this._keepMerge}
      >
        ${i.keep}
      </button>
    </div>`}_shownParts(e,r){let n=this._partsLeft(e,r);return n.length>1?n:[]}_partsLeft(e,r){if(this._details?.parcel.id!==e.id)return[];let n=this._partsGone;return r.filter(s=>!s.some(a=>n.has(a)))}_renderMergeParts(e,r,n){let s=this._shownParts(e,r);if(!s.length)return c;let a=this._details?.origins??[],o=we(e),d=this._busy?"true":"false";return l`<ul
      class="possible-list"
      data-merge-parts=${n?"hand":"auto"}
      aria-label=${i.mergePartsLabel}
    >
      ${s.map((u,h)=>{let f=ai(a,u);return l`<li class="possible-item">
          <span class="grow">${f}</span>
          <button
            type="button"
            class="btn"
            data-undo-part=${String(h)}
            aria-label=${p(i.undoPartLabel,{part:f,box:o})}
            aria-disabled=${d}
            @click=${()=>this._undoPart(u,n,f,h)}
          >
            ${i.undo}
          </button>
        </li>`})}
    </ul>`}_renderHandMergeNotice(e){let r=e.hand_merged?.parcels??0,n=this._mergeWaits(e,hi)?"true":"false",s=we(e),a=this._partsLeft(e,e.hand_merged?.parts??[]),o=a.length>1?a.length:0,[d]=a,u=p(i.undoHandMergeLabel,{box:s});if(o)u=p(i.undoAllHandMergeLabel,{count:o,box:s});else if(d!==void 0&&a.length===1){let h=ai(this._details?.origins??[],d);u=p(i.undoPartLabel,{part:h,box:s})}else r>1&&(u=p(i.undoHandMergeManyLabel,{count:r,box:s}));return l`<div class="alert" data-hand-merged>
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow"
        >${r>1?p(i.handMergedMany,{count:r}):i.handMergedOne}</span
      >
      <button
        type="button"
        class="btn"
        data-undo-hand-merge
        aria-label=${u}
        aria-disabled=${n}
        @click=${this._undoHandMerge}
      >
        ${o?i.undoAll:i.undo}
      </button>
    </div>`}_renderInferredNotice(e){let r=this._busy?"true":"false",n=x(e);return l`<div class="alert warning">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${ea(e)}</span>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.undoInferredLabel,{title:n})}
        aria-disabled=${r}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.keepInferredLabel,{title:n})}
        aria-disabled=${r}
        @click=${this._keepInferred}
      >
        ${i.keep}
      </button>
    </div>`}_renderHandNotice(e){return l`<div class="alert">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${i.handDeliveredNotice}</span>
      <button
        type="button"
        class="btn"
        data-undo-delivered
        aria-label=${p(i.undoHandDeliveredLabel,{title:x(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
    </div>`}_renderShopNotice(e,r){let n=x(e);return l`<div class="alert" data-shop-delivered>
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${p(i.shopDeliveredNotice,{shop:r})}</span>
      <button
        type="button"
        class="btn"
        data-undo-shop-delivered
        aria-label=${p(i.undoShopDeliveredLabel,{shop:r,title:n})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
    </div>`}_renderNotMineNotice(e){return l`<div class="alert" data-not-mine>
      <ha-icon icon="mdi:package-variant-remove" aria-hidden="true"></ha-icon>
      <span class="grow">${i.notMineNotice}</span>
      <button
        type="button"
        class="btn"
        data-unarchive
        aria-label=${p(i.undoNotMineLabel,{title:x(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._unarchive}
      >
        ${i.undo}
      </button>
    </div>`}_renderAwaitingNotice(e){let r=x(e),n=U(e.order_link);return l`<div class="alert" data-awaiting-number>
      <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
      <div class="grow">
        <span>${n?i.awaitingNumberNotice:i.awaitingNumberNoLinkNotice}</span>
        <div class="alert-buttons">
          ${n?l`<a
                class="btn"
                href=${n}
                target="_blank"
                rel="noopener noreferrer"
                aria-label=${`${p(i.openOrderPageLabel,{title:r})} ${i.opensInNewTab}`}
              >
                ${i.openOrderPage}<ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
              </a>`:c}
          <button
            type="button"
            class="btn"
            data-mode="number"
            aria-label=${p(i.addTrackingNumberLabel,{title:r})}
            @click=${this._addNumber}
          >
            ${i.addTrackingNumber}
          </button>
        </div>
      </div>
    </div>`}_renderAttentionNotice(e){let r=this.locale;return l`<div class="alert warning" data-attention>
      <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
      <span class="grow">${e.attention.map(n=>Ba(n,r)).join(" ")}</span>
    </div>`}_renderFacts(e){let r=this.locale,n=D(e),s=n||e.restricted?null:e.estimate,a=K(e.window_start,e.window_end,r),o=T(e),d=e.restricted?null:U(e.tracking_url),u=e.restricted?null:U(e.manage_url),h=e.restricted?null:U(e.live_url),f=e.tracking_number?.trim()??"",m=this._details?.orders??[],g=oa(this.snapshot?.parcels??[],e),y=this._details?.parcel.id===e.id?this._details.parcel:null,w=e.has_code?y?.pickup_code??null:null,_=this._returnsOf(e),b=(De,Ni,Ii)=>Ii?l`<div><dt id=${Ii} tabindex="-1">${De}</dt><dd>${Ni}</dd></div>`:l`<div><dt>${De}</dt><dd>${Ni}</dd></div>`,C=na(e,r),X=e.restricted?null:e.return_window,fe=this.snapshot?.settings.today??"",Yt=ia(e,fe,r),et=Cn(e,r),Tt=Zs(e),Rt=Qs(e),Pt=e.restricted?null:U(e.pickup_map_url),Y=e.restricted?null:U(e.pay_url),Ie=e.bring_id?l`<p class="hint" data-bring-id>${i.bringId}</p>`:c,Oi=this._recipientFact(e);return l`<dl class="facts">
      ${b(i.status,ra(e,r,fe),Ur)}
      ${this._renderRiding(e,b)}
      ${Oi?b(i.recipientLabel,Oi):c}
      ${e.customs?b(i.customs,l`<span data-customs>${oi(e.customs,r)}</span>${Y?l`<a class="link" href=${Y} target="_blank" rel="noopener noreferrer" data-pay>
                  ${i.payCustoms}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:e.customs.payment?l`<p class="hint" data-pay-through>${jo(e)}</p>`:c}`):c}
      ${C?b(i.delivered,C):c}
      ${X?b(X.report?i.reportBy:i.returnBy,this._returnWindowFact(X)):c}
      ${Yt?b(i.nextAttempt,Yt):c}
      ${n?b(i.expected,`${M(n.start,n.end,r,se)}${Tt?` \xB7 ${Tt}`:""}`):s?b(i.expected,l`${Cr(s,r,se)}
                <p class="hint" data-estimate-reason>${za(s,e)}</p>`):c}
      ${a?b(i.timeWindow,a):c}
      ${_.length?b(i.returnBadge,l`<ul>
              ${_.map(De=>this._renderReturnLink(De))}
            </ul>`):c}
      ${o||d||!e.restricted?b(i.carrier,l`${o??(e.restricted?"":i.notKnownYet)}${d?l`<a class="link" href=${d} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}${u&&u!==d?l`<a
                  class="link"
                  href=${u}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-manage
                >
                  ${i.manageDelivery}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}${h&&h!==d&&h!==u?l`<a
                  class="link"
                  href=${h}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-live
                >
                  ${i.trackLive}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
      ${f?l`<div>
            <dt><label for="tracking-number">${i.trackingNumber}</label></dt>
            <dd class="copy-row">
              <input id="tracking-number" readonly .value=${f} spellcheck="false" />
              <button
                type="button"
                class="btn"
                aria-label=${i.copyTrackingNumber}
                @click=${this._copy}
              >
                <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.copy}
              </button>
              <span class="copy-status hint" role="status">
                ${this._copyState==="copied"?i.copied:this._copyState==="failed"?i.copyFailed:""}
              </span>
            </dd>
          </div>`:c}
      ${g.length?b(i.packagesInShipment,l`<ul class="packages">
              ${g.map(De=>this._renderPackage(De,e.id))}
            </ul>`):c}

      ${e.merchant?b(i.merchant,e.merchant):c}
      ${e.seller?b(i.seller,e.seller):c}
      ${Rt?b(i.parcelAppName,Rt):c}
      ${this._renderOrders(e,m,b)}
      ${e.references.length?b(i.references,e.references.join(", ")):c}
      ${e.items.length?b(i.items,l`<ul>
              ${e.items.map(De=>l`<li>${De}</li>`)}
            </ul>`):c}
      ${e.pickup_point?b(i.pickupPoint,l`${e.pickup_point}${Pt?l`<a class="link" href=${Pt} target="_blank" rel="noopener noreferrer" data-map>
                  ${i.pickupMap}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}${Ie}`):c}
      ${et?b(i.collectBy,e.collect_by_typical?l`${et} · ${i.typical}
                  <p class="hint" data-typical>${i.collectTypicalHint}</p>
                  ${e.pickup_point?c:Ie}`:l`${et}${e.pickup_point?c:Ie}`):e.collect_soon?b(i.collectBy,l`<span data-collect-soon>${i.collectSoon}</span>${e.pickup_point?c:Ie}`):c}
      ${w?b(i.pickupCode,l`${w}<button
                type="button"
                class="link-btn"
                data-show-code
                data-mode="code"
                @click=${this._showCode}
              >
                ${i.showCode}
              </button>`):c}
      ${e.restricted?c:b(i.parcelId,e.id)}
    </dl>`}_code(e){let r=this._details?.parcel.id===e.id?this._details.parcel:null;return e.has_code?r?.pickup_code??null:null}_renderCounter(e){let r=this._code(e),n=e.pickup_point?.split(",")[0]?.trim()||null,s=Cn(e,this.locale);return l`<div class="counter">
      <p class="hint">${i.pickupCode}</p>
      <p class="counter-code" data-counter-code>
        <span aria-hidden="true">${r??""}</span><span class="sr-only">${Wo(r??"")}</span>
      </p>
      ${n?l`<p>${n}</p>`:c}
      ${s?l`<p class="hint" data-counter-collect>
            ${i.collectBy}
            ${s}${e.collect_by_typical?` (${i.typical})`:""}
          </p>`:c}
      <p class="hint">${i.counterHint}${e.bring_id?` ${i.bringId}`:""}</p>
    </div>`}_shareStatus(){switch(this._shareState){case"shared":return i.shared;case"copied":return i.copied;case"failed":return i.shareFailed;default:return""}}_renderShare(e){let r=this._code(e),n=e.tracking_number?.trim(),s=qo(e,{number:this._shareNumber,code:this._shareCode?r:null},this.locale,this.snapshot?.settings.today??"");return l`<h3 class="section-title">${i.shareTitle}</h3>
      ${n?l`<label class="check-row">
            <input
              type="checkbox"
              data-share-number
              .checked=${j(this._shareNumber)}
              @change=${a=>{this._shareNumber=a.target.checked,this._shareState="idle"}}
            />
            <span>${i.shareNumber}</span>
          </label>`:c}
      ${r?l`<label class="check-row">
            <input
              type="checkbox"
              data-share-code
              .checked=${j(this._shareCode)}
              @change=${a=>{this._shareCode=a.target.checked,this._shareState="idle"}}
            />
            <span>${i.shareCode}</span>
          </label>`:c}
      <textarea
        id="share-text"
        class="share-text"
        readonly
        rows="6"
        aria-label=${i.shareTitle}
        .value=${s}
      ></textarea>
      <p class="hint">${i.shareHint}</p>
      <p class="copy-status hint" role="status">${this._shareStatus()}</p>`}_renderHelp(e){let r=e.order_links.filter(n=>n.order!==null);return l`<h3 class="section-title">${i.notReceivedTitle}</h3>
      <textarea
        id="help-text"
        class="share-text"
        readonly
        rows="9"
        aria-label=${i.notReceivedTitle}
        .value=${Ko(e,this.locale)}
      ></textarea>
      <p class="hint">${i.notReceivedHint}</p>
      ${r.length?l`<p>${r.map(n=>this._renderOrderLink(n,i.openOrder))}</p>`:c}
      <p class="copy-status hint" role="status">${this._shareStatus()}</p>`}_showCode(){this._setMode("code")}_startShare(){this._shareNumber=!0,this._shareCode=!1,this._shareState="idle",this._setMode("share")}_startHelp(){this._shareState="idle",this._setMode("help")}async _shareNow(){let e=this.renderRoot.querySelector("#share-text"),r=e?.value??"";if(this._shareState="idle",typeof navigator.share=="function")try{await navigator.share({text:r}),this._shareState="shared";return}catch(n){if(n instanceof DOMException&&n.name==="AbortError")return}this._shareState=await Go(r,e)?"copied":"failed"}async _copyHelp(){let e=this.renderRoot.querySelector("#help-text");this._shareState=await Go(e?.value??"",e)?"copied":"failed"}_renderOrders(e,r,n){let s=this.locale,a=e.restricted?[]:e.order_links;if(!r.length&&!a.length)return e.order_numbers.length?n(i.orders,e.order_numbers.join(", ")):c;let o=r.length?r.map(u=>({number:u.number,placed:u.placed_at})):e.order_numbers.map(u=>({number:u,placed:null})),d=a.filter(u=>u.order===null);return n(i.orders,l`<ul>
        ${o.map(u=>{let h=a.find(f=>f.order===u.number);return l`<li>
            ${u.number}${u.placed?` \xB7 ${I(u.placed,s)}`:""}
            ${h?this._renderOrderLink(h,i.openOrder):c}
          </li>`})}
        ${d.map(u=>l`<li>${this._renderOrderLink(u,i.openOrders)}</li>`)}
      </ul>`)}_renderOrderLink(e,r){let n=U(e.url);return n?l`<a class="link" href=${n} target="_blank" rel="noopener noreferrer" data-order-link>
          ${r}<span class="sr-only">${e.order?` ${e.order}`:""} ${i.opensInNewTab}</span>
          <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
        </a>`:c}_renderReturnLink(e){let r=this.snapshot?.settings.today??"",n=`${Ut(e,r)} \xB7 ${$(e.day,this.locale)}`;return e.restricted?l`<li>${n}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openReturn(e.id)}
      >
        ${n}
      </button>
    </li>`}_openReturn(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(Ss,{detail:e})))}_statusText(e){let r=this.locale,n=D(e),s=e.delivered_undated?e.delivered_timeless&&le(e.delivered_at,r,Re)||i.dateNotKnownInline:e.delivered_at?I(e.delivered_at,r):n?M(n.start,n.end,r):"";return[te(e),s].filter(Boolean).join(" \xB7 ")}_matches(e){return ba(e,In(this.snapshot?.merge_suggestions,e.id),this._dayContext())}_riding(e){let r=this.snapshot?.parcels??[],n=Bn(r,e);return n.length?n:Oa(r,e)}_renderRiding(e,r){let n=this._riding(e);if(!n.length)return c;let s=new Map(this._matches(e).map(m=>[m.parcel.id,m])),a=n.flatMap(m=>s.get(m.id)??[]),o=[...s.values()].filter(m=>!a.includes(m)),d=Dn(a)&&!o.some(m=>m.reason==="box_more"),u=Bn(this.snapshot?.parcels??[],e).length>0,h=m=>this._focusAfterAnswer(n.map(g=>g.id),m,g=>`[${u?"data-may-hold":"data-may-be-in"}] [data-parcel="${CSS.escape(g)}"]`,`#${ci}`),f=l`<ul class="packages" data-may-hold=${u?"":c}
      data-may-be-in=${u?c:""}
      aria-describedby=${u?"may-hold-hint":c}
    >
      ${H(n,m=>m.id,m=>this._renderRidingItem(e,m,u,s.get(m.id),()=>h(m.id)))}
    </ul>`;return u?r(e.status==="delivered"?i.mayHaveHeld:i.mayHold,l`<p class="hint" id="may-hold-hint" data-may-hold-hint>${i.mayHoldHint}</p>
        ${f}
        ${d?l`<div class="row-actions">
              <button
                type="button"
                class="btn"
                data-box-done
                aria-label=${p(i.boxDoneLabel,{title:we(e)})}
                aria-disabled=${this._busy?"true":"false"}
                @click=${()=>this._boxDone(a[0]?.suggestionId,h(null))}
              >
                ${i.done}
              </button>
            </div>`:c}`,ci):r(n.length===1?i.mayBeInPackage:i.mayBeInPackages,f,ci)}_renderRidingItem(e,r,n,s,a){let o=n?bt(r)??x(r):we(r),d=n?o:bt(e)??x(e),u=n?we(e):o,h=this._statusText(r),f=()=>`[${n?"data-may-be-in":"data-may-hold"}] [data-parcel="${CSS.escape(e.id)}"]`,m=this._busy?"true":"false";return l`<li>
      <button
        type="button"
        class="link-btn"
        data-parcel=${r.id}
        aria-label=${p(n?i.showOrder:i.showPackage,{name:o})}
        aria-disabled=${m}
        @click=${()=>this._switchTo(r.id,f())}
      >
        ${o}</button
      >${h?` \xB7 ${h}`:""}
      ${s?l`${Ht(e,s.parcel)?l`<p class="hint" data-makes-private>${i.mergeMakesPrivate}</p>`:c}<span class="possible-actions">
              <button
                type="button"
                class="btn"
                data-accept
                aria-label=${p(i.mergeIntoBoxLabel,{order:d,box:u})}
                aria-disabled=${m}
                @click=${()=>this._acceptPossible(s,a())}
              >
                ${i.mergeSuggested}
              </button>
              <button
                type="button"
                class="btn"
                data-dismiss
                aria-label=${p(i.notInBoxLabel,{order:d,box:u})}
                aria-disabled=${m}
                @click=${()=>this._dismissPossible(s,a())}
              >
                ${i.notThisOne}
              </button>
            </span>`:c}
    </li>`}_renderPackage(e,r){let n=e.tracking_number?.trim()||x(e),s=this._statusText(e);return e.id===r?l`<li aria-current="true" tabindex="-1" data-current-package>
        <strong>${n}</strong>${s?` \xB7 ${s}`:""}
      </li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-label=${p(i.showPackage,{name:n})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._switchTo(e.id)}
      >
        ${n}</button
      >${s?` \xB7 ${s}`:""}
    </li>`}_renderTimeline(e){if(!e.length)return l`<p class="muted">${i.noTimeline}</p>`;let r=this.locale;return l`<ol class="timeline">
      ${yu(e,r).map(n=>{if("count"in n)return this._renderNotes(n,r);let s=de(n.status),a=`${n.time}\0${n.label}`,o=n.translated?.trim()||null,d=o!==null&&this._originals.has(a),u=(o!==null&&!d?o:n.label).trim(),f=[n.undated?n.timeless&&le(n.time,r,Re)||i.dateNotKnown:I(n.time,r),We(n.source)].filter(Boolean).join(" \xB7 ");return l`<li style=${oe({"--dot-color":mt(n.status)})}>
          <span class="dot" aria-hidden="true"></span>
          <div class="entry-title">${s}</div>
          ${u&&u!==s?l`<div>${u}</div>`:c}
          ${o!==null?l`<div class="entry-meta" data-translated>
                ${d?i.timelineOriginal:i.timelineTranslated} ·
                <button type="button" class="link-btn" @click=${()=>this._toggleOriginal(a)}>
                  ${d?i.timelineShowTranslation:i.timelineShowOriginal}
                </button>
              </div>`:c}
          ${f?l`<div class="entry-meta">${f}</div>`:c}
        </li>`})}
    </ol>`}_toggleOriginal(e){let r=new Set(this._originals);r.delete(e)||r.add(e),this._originals=r}_renderNotes(e,r){let n=Xs(e.home),s=e.count===1?n:p(e.count===2?i.homeTwice:i.homeTimes,{note:n,count:e.count}),o=[e.count===1?I(e.last,r):zs(e.first,e.last,r),We("home")].filter(Boolean).join(" \xB7 ");return l`<li class="note" style=${oe({"--dot-color":mt("home")})}>
      <span class="dot" aria-hidden="true"></span>
      <div class="entry-title">${s}</div>
      <div class="entry-meta">${o}</div>
    </li>`}_renderDateForm(){let e=this._dateForm,r=this._formError,n=(s,a,o,d=!1)=>{let u=r?.field===s;return l`<label class="field">
        <span class="field-label">${a}</span>
        <input
          type=${o}
          name=${s}
          .value=${j(e[s])}
          ?data-first=${d}
          aria-invalid=${u?"true":"false"}
          aria-describedby=${u?"date-error":c}
          @input=${this._onDateInput}
        />
      </label>`};return l`<form id="date-form" novalidate @submit=${this._saveDate}>
      <div class="form-grid">
        ${n("eta_start",i.fieldEtaStart,"date",!0)}
        ${n("eta_end",i.fieldEtaEnd,"date")}
        ${n("window_start",i.fieldWindowStart,"time")}
        ${n("window_end",i.fieldWindowEnd,"time")}
      </div>
      ${r?l`<div class="alert error" id="date-error" role="alert">
            <span class="grow">${r.message}</span>
          </div>`:c}
    </form>`}_renderNumberForm(){let e=this._numberError;return l`<form id="number-form" novalidate @submit=${this._saveNumber}>
      <label class="field">
        <span class="field-label">${i.fieldTrackingNumber}</span>
        <input
          name="tracking_number"
          required
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          data-first
          .value=${j(this._numberForm)}
          aria-invalid=${e?"true":"false"}
          aria-describedby=${e?"number-error number-hint":"number-hint"}
          @input=${this._onNumberInput}
        />
      </label>
      <p class="hint" id="number-hint">${i.addTrackingNumberHint}</p>
      ${e?l`<div class="alert error" id="number-error" role="alert">
            <span class="grow">${e}</span>
          </div>`:c}
    </form>`}_renderMerge(e){let{pool:r,shown:n,target:s}=this._mergeChoice(e),a=r.likely.length+r.older.length;if(!a)return l`<p class="empty">${i.noMergeCandidates}</p>`;let o=this._mergeQuery.trim()!=="",d=a>_u,u=this._mergeOlder&&!o?r.likely.length:-1,h=!o&&!this._mergeOlder&&r.older.length>0,f=zt(e,this.locale);return l`<p id="merge-intro">${i.mergeIntro}</p>
      ${f?l`<p class="hint" id="merge-evidence" data-amazon-tracking>${f}</p>`:c}
      ${d?l`<label class="field">
            <span class="field-label">${i.mergeSearch}</span>
            <input
              type="search"
              data-first
              autocomplete="off"
              placeholder=${i.mergeSearchPlaceholder}
              .value=${j(this._mergeQuery)}
              @input=${this._onMergeQuery}
            />
          </label>`:c}
      <fieldset class="merge-list" aria-describedby=${f?"merge-intro merge-evidence":"merge-intro"}>
        <legend class="sr-only">${i.mergeChoose}</legend>
        ${n.map((m,g)=>this._renderCandidate(m,e.id,{checked:m.id===s,first:!d&&g===0,olderFirst:g===u}))}
        ${o&&!n.length?l`<p class="empty">${i.mergeNoMatch}</p>`:c}
      </fieldset>
      ${h?l`<button
            type="button"
            class="link-btn"
            ?data-first=${!d&&!n.length}
            @click=${this._showOlderMerge}
          >
            ${p(i.mergeShowOlder,{count:String(r.older.length)})}
          </button>`:c}
      ${this._mergeHint&&!s?l`<p class="hint merge-hint" role="alert">${i.mergeChooseFirst}</p>`:c}
      ${this._mergeAsk&&s?this._renderMergeQuestion(e,s):c}`}_renderMergeQuestion(e,r){let n=this.snapshot?.parcels.find(o=>o.id===r);if(!n)return c;let{today:s}=this._dayContext(),a=p(i.mergeConflictQuestion,{first:Lr(e,this.locale,s),second:Lr(n,this.locale,s)});return l`<p class="hint merge-conflict" role="alert" data-merge-question>
      ${a} ${i.mergeConflictSplit}
    </p>`}_renderCandidate(e,r,n){return l`<label class="merge-option">
      <input
        type="radio"
        name="merge-target"
        value=${e.id}
        .checked=${j(n.checked)}
        ?data-first=${n.first}
        ?data-older-first=${n.olderFirst}
        @change=${this._onMergeTarget}
      />
      ${this._renderCandidateLines(e,r)}
    </label>`}_renderCandidateLines(e,r){let n=wt(e,this.locale),s=n.items?null:oo(ya(this.snapshot?.merge_suggestions,e.id,r)),a=zt(e,this.locale),o=fa(e.id,this._ruledOut(r),this._pointsElsewhere(r)),d=this._anotherPackage(e,r);return l`<span class="merge-lines">
      <span class="merge-line"><strong>${n.title}</strong> · ${n.when}</span>
      ${d?l`<span class="merge-line ruled-out" data-another-package>
            <ha-icon icon="mdi:package-variant-closed-remove" aria-hidden="true"></ha-icon>
            <span>${d}</span>
          </span>`:c}
      ${o==="ruled_out"?l`<span class="merge-line ruled-out" data-ruled-out>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonRulesOut}</span>
          </span>`:c}
      ${o==="elsewhere"?l`<span class="merge-line ruled-out" data-points-elsewhere>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonPointsElsewhere}</span>
          </span>`:c}
      <span class="merge-line muted">${n.carrier}</span>
      ${a?l`<span class="merge-line muted" data-amazon-tracking>${a}</span>`:c}
      ${n.emails?l`<span class="merge-line muted">${n.emails}</span>`:c}
      <span class="merge-line items ${n.items?"":"muted"}">
        ${n.items??n.noItems}
      </span>
      ${s?l`<span class="merge-line items" data-also>${s}</span>`:c}
    </span>`}_anotherPackage(e,r){let n=this._parcel,{today:s,timeZone:a}=this._dayContext();return n?.id!==r||!Rr(n,e,a)?null:p(i.mergeAnotherPackage,{package:Lr(e,this.locale,s)})}_dayContext(){let e=this.snapshot?.settings;return{today:e?.today??"",timeZone:e?.time_zone??Intl.DateTimeFormat().resolvedOptions().timeZone}}_renderSplit(){return l`<fieldset aria-describedby="split-hint">
        <legend>${i.splitIntro}</legend>
        <div class="split-list">
          ${this._splitRows.map((e,r)=>l`<label class="check-row split-row">
              <input
                type="checkbox"
                .value=${e.lead}
                .checked=${j(this._splitSelection.includes(e.lead))}
                ?data-first=${r===0}
                @change=${this._onSplitChange}
              />
              <span class="origin-body">${this._renderOriginBody(e,!0)}</span>
            </label>`)}
        </div>
      </fieldset>
      <p class="hint" id="split-hint">${i.splitHint}</p>`}_renderActions(e){let r=this._busy?"true":"false",n=l`<button type="button" class="btn" data-cancel @click=${this._backToView}>
      ${i.cancel}
    </button>`;switch(this._mode){case"date":case"number":return l`<div class="dialog-actions">
          ${n}
          <button
            type="submit"
            form=${`${this._mode}-form`}
            class="btn primary"
            aria-disabled=${r}
          >
            ${i.save}
          </button>
        </div>`;case"merge":{let{pool:s,target:a}=this._mergeChoice(e);return l`<div class="dialog-actions">
          ${n}
          ${s.likely.length+s.older.length?l`<button
                type="button"
                class="btn primary"
                aria-disabled=${this._busy||!a?"true":"false"}
                @click=${this._merge}
              >
                ${this._mergeAsk&&a?i.mergeAnyway:i.mergeConfirm}
              </button>`:c}
        </div>`}case"split":{let s=wn(this._splitChosen,this._splitRows.length);return l`<div class="dialog-actions">
          ${n}
          <button
            type="button"
            class="btn primary"
            aria-disabled=${this._busy||!s?"true":"false"}
            @click=${this._split}
          >
            ${i.splitConfirm}
          </button>
        </div>`}case"archive":return l`<div class="dialog-actions">
          ${n}
          <button
            type="button"
            class="btn primary danger"
            aria-disabled=${r}
            @click=${this._archive}
          >
            ${i.archive}
          </button>
        </div>`;case"code":return l`<div class="dialog-actions">
          <button type="button" class="btn primary" data-cancel @click=${this._backToView}>
            ${i.done}
          </button>
        </div>`;case"share":case"help":{let s=this._mode==="share",a=s&&typeof navigator.share=="function";return l`<div class="dialog-actions">
          <button type="button" class="btn" data-cancel @click=${this._backToView}>
            ${i.done}
          </button>
          <button
            type="button"
            class="btn primary"
            data-first
            @click=${s?this._shareNow:this._copyHelp}
          >
            <ha-icon
              icon=${a?"mdi:share-variant":"mdi:content-copy"}
              aria-hidden="true"
            ></ha-icon
            >${a?i.share:i.copy}
          </button>
        </div>`}default:{let s=this._splitRows.length>=2;return l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
          <button type="button" class="btn" data-mode="date" @click=${this._editDate}>
            ${i.editDate}
          </button>
          ${Ro(e,this.snapshot?.settings.user_is_admin===!0)?l`<button
                type="button"
                class="btn"
                data-check-again
                title=${i.checkAgainHint}
                aria-disabled=${r}
                @click=${this._checkAgain}
              >
                ${this._checking?i.checkingAgain:i.checkAgain}
              </button>`:c}
          <button type="button" class="btn" data-mode="merge" @click=${this._startMerge}>
            ${i.mergeWith}
          </button>
          ${s?l`<button type="button" class="btn" data-mode="split" @click=${this._startSplit}>
                ${i.split}
              </button>`:c}
          ${zo(e)?l`<button type="button" class="btn" data-mode="share" @click=${this._startShare}>
                ${i.share}
              </button>`:c}
          ${e.status==="delivered"&&!e.restricted?l`<button type="button" class="btn" data-mode="help" @click=${this._startHelp}>
                ${i.notReceived}
              </button>`:c}
          ${e.archived?c:l`<button
                type="button"
                class="btn danger"
                data-mode="archive"
                @click=${this._startArchive}
              >
                ${i.archive}
              </button>`}
          ${at(e.status)?l`<span class="spacer"></span>
                <button
                  type="button"
                  class="btn"
                  aria-disabled=${r}
                  @click=${this._markDelivered}
                >
                  <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markDelivered}
                </button>`:c}
        </div>`}}}_setMode(e){this._mode=e,this._error=null,this._formError=null,this.focusAfterRender(e==="archive"?"[data-cancel]":"[data-first]","[data-cancel]")}_backToView(){let e=this._mode;this._mode="view",this._error=null,this._formError=null,this._resetNumber(),this.focusAfterRender(`[data-mode="${e}"]`)}_editDate(){let e=this._parcel;this._dateForm=e?Ms(e):Vo,this._setMode("date")}_addNumber(){this._resetNumber(),this._setMode("number")}_startMerge(){this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._mergeAsk=!1,this._setMode("merge")}_startSplit(){this._splitSelection=[],this._setMode("split")}_startArchive(){this._setMode("archive")}_parcelService(e,r,n,s){let a=this.hass,o=this._parcel;!a||!o||this.runAction(()=>Se(a,e,{parcel_id:o.id,...r}),n,s)}_confirm(){this._parcelService("update",{confirm:!0})}_mergeWaits(e,r=pi){return this._busy||this._settledMerge!==null&&this._settledMerge===r(e)}_undoMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let r=pi(e);this._originNotice=null,this._parcelService("undo_merge",{by_hand:!1},()=>{this._settledMerge=r,this._originNotice={text:i.mergeUndoneNotice,undo:null,show:null},this._focusAfterUndo([di])})}_undoPart(e,r,n,s=0){this._busy||(this._originNotice=null,this._parcelService("undo_merge",{by_hand:r,origins:[...e]},()=>{this._partsGone=new Set([...this._partsGone,...e]),this._originNotice={text:p(i.mergePartUndoneNotice,{part:n}),undo:null,show:null},this._load();let a=`[data-merge-parts="${r?"hand":"auto"}"]`;this._focusAfterUndo([`${a} [data-undo-part="${s}"]`,...s>0?[`${a} [data-undo-part="${s-1}"]`]:[],r?di:li])}))}_focusAfterUndo(e,r=!0){this.focusFirstAfterRender([...e,...r?["[data-origin-notice]"]:[],`#${Ur}`])}_undoHandMerge(){let e=this._parcel;if(!e||this._mergeWaits(e,hi))return;let r=hi(e);this._originNotice=null,this._parcelService("undo_merge",{by_hand:!0},()=>{this._settledMerge=r,this._originNotice={text:i.mergeUndoneNotice,undo:null,show:null},this._focusAfterUndo([li])})}_keepMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let r=pi(e);this._parcelService("update",{confirm_merge:!0},()=>{this._settledMerge=r})}_unarchive(){this._parcelService("unarchive",{})}_undoDelivery(){this._parcelService("undo_delivery",{})}_keepInferred(){this._parcelService("update",{confirm_delivery:!0})}_markDelivered(){this._parcelService("mark_delivered",{})}async _checkAgain(){let e=this.hass,r=this._parcel;if(!e||!r||this._busy)return;let n=++this._checkRun,s=ii(null);this._checkStatus=null,this._checking=!0,await this.runAction(async()=>{let a=await L(e,"parcel/check_again",{parcel_id:r.id});s=ii(a)},()=>{let a=this.snapshot?.settings;this._checkStatus=Po(s,{enabled:a?.ai_enabled===!0,mode:a?.ai_mode??"off"})}),n===this._checkRun&&(this._checking=!1)}_dismissCheckStatus(){this._checkStatus=null}_archive(){this._parcelService("archive",{},()=>this.closeDialog())}_onPrivateClick(e){this._busy&&e.preventDefault()}_returnWindowFact(e){let r=this.snapshot?.settings.today??"",n=r?ee(r,e.last_day):null,s=n===null?"":n<=0?i.returnLastDay:n===1?i.returnOneDayLeft:p(i.returnDaysLeft,{count:String(n)}),a=e.report?i.reportTypicalHint:i.returnTypicalHint;return l`${$(e.last_day,this.locale,se)}${s?` \xB7 ${s}`:""}${e.typical?l`<p class="hint" data-return-hint>${a}</p>`:c}`}_toggleReminder(e){let r=e.currentTarget.checked,n=this.hass,s=this._parcel;!n||!s||this._busy||(this._pendingReminder=r,this.runAction(async()=>{try{await Se(n,"update",{parcel_id:s.id,return_reminder:r})}catch(a){throw this._pendingReminder=null,a}}))}_togglePrivate(e){let r=e.currentTarget.checked,n=this.hass,s=this._parcel;!n||!s||this._busy||(this._pendingPrivate=r,this.runAction(async()=>{try{await Se(n,"update",{parcel_id:s.id,private:r})}catch(a){throw this._pendingPrivate=null,a}}))}_onDateInput(e){let r=e.currentTarget,n=r.name;this._dateForm={...this._dateForm,[n]:r.value},this._formError=null}_saveDate(e){e.preventDefault();let r=this._parcel;if(!r||this._busy)return;let n=this._dateForm,s=pr(n);if(s){this._formError=s,this.focusAfterRender(`[name="${s.field}"]`);return}let a=Ls(r.id,n);this._parcelService("update",a,()=>this._backToView())}_onNumberInput(e){let r=e.currentTarget;r.value!==this._numberForm&&(this._numberError=null),this._numberForm=r.value}_saveNumber(e){if(e.preventDefault(),!this._parcel||this._busy)return;let r=this._numberForm.trim(),n=Cs(r);if(this._numberError=n,n){this.focusAfterRender('[name="tracking_number"]');return}this._parcelService("update",{tracking_number:r},()=>this._numberSaved(),s=>{this._numberError=s,this.focusAfterRender('[name="tracking_number"]')})}_numberSaved(){this._mode="view",this._resetNumber(),this.focusAfterRender('[data-mode="date"]')}_mergePool(e){let r=this.snapshot;if(!r)return{likely:[],older:[]};let n=new Set([...this._ruledOut(e.id),...this._pointsElsewhere(e.id)]);return ma(r.parcels,e,this._dayContext(),n)}_ruledOut(e){let r=this._details;return new Set(r?.parcel.id===e?r.contradicted:[])}_pointsElsewhere(e){let r=this._details;return new Set(r?.parcel.id===e?r.elsewhere:[])}_mergeChoice(e){let r=this._mergePool(e),n=this._mergeQuery.trim(),s=r.likely;n?s=ga([...r.likely,...r.older],n):this._mergeOlder&&(s=[...r.likely,...r.older]);let a=s.some(o=>o.id===this._mergeTarget)?this._mergeTarget:"";return{pool:r,shown:s,target:a}}_onMergeTarget(e){this._mergeTarget=e.currentTarget.value,this._mergeHint=!1,this._mergeAsk=!1}_onMergeQuery(e){this._mergeQuery=e.currentTarget.value}_showOlderMerge(){this._mergeOlder=!0,this.focusAfterRender("[data-older-first]")}_acceptPossible(e,r){let n=this.hass;if(!n)return;let s=null;this.runAction(async()=>{let a=await L(n,"suggestion/accept",{suggestion_id:e.suggestionId,parcel_id:e.candidateId});s=typeof a?.parcel_id=="string"?a.parcel_id:null},()=>{s!==null&&s!==this._parcelId&&(this._parcelId=s,this._details=null,this._loadError=null,this._loadPrivate=!1,this._load()),r()})}_dismissPossible(e,r){let n=this.hass;n&&this.runAction(()=>L(n,"suggestion/dismiss",{suggestion_id:e.suggestionId,parcel_id:e.candidateId}),r)}_merge(){let e=this.hass,r=this._parcel;if(!e||!r)return;let{target:n}=this._mergeChoice(r);if(!n){this._mergeHint=!0,this.focusAfterRender('input[name="merge-target"]');return}let s=this.snapshot?.parcels.find(o=>o.id===n),{timeZone:a}=this._dayContext();if(!this._mergeAsk&&s&&Rr(r,s,a)){this._mergeAsk=!0,this._mergeAskedAt=Date.now(),this.focusAfterRender("[data-cancel]");return}this._mergeAsk&&Date.now()-this._mergeAskedAt<mu||this.runAction(()=>Se(e,"merge",{parcel_ids:[r.id,n]}),()=>this._backToView())}_onSplitChange(e){let r=e.currentTarget,n=this._splitSelection.filter(s=>s!==r.value);this._splitSelection=r.checked?[...n,r.value]:n}_split(){let e=this._splitRows,r=this._splitChosen;wn(r,e.length)&&this._parcelService("split",{origins:Ho(e,r)},()=>this._backToView())}_onOriginsToggle(e){this._originsOpen=e.currentTarget.open}_toggleFold(e){let r=new Set(this._openFolds);r.delete(e)||r.add(e),this._openFolds=r}_dismissOriginNotice(){this._originNotice=null}_showParcel(e){e!==null&&this._switchTo(e)}async _focusOrigins(){if(await this.updateComplete,!this.isOpen)return;let e=this.renderRoot.querySelector("dialog [data-origins-summary]");e?e.focus():this.focusInDialog("[data-autofocus]")}_moveRow(e){let r=this.hass,n=this._parcel;if(!r||!n||this._busy)return;let s=n.id,a=null;this._originNotice=null,this.runAction(async()=>{a=await ls(r,"split",{parcel_id:s,origins:e.ids})},()=>{let o=a;this._originNotice={text:i.movedNotice,undo:o===null?null:()=>this._moveBack(s,o),show:o},this._load(),this._focusOrigins()})}_moveBack(e,r){let n=this.hass;!n||this._busy||this.runAction(()=>Se(n,"merge",{parcel_ids:[e,r]}),()=>{this._originNotice={text:i.movedBackNotice,undo:null,show:null},this._load(),this._focusOrigins()})}_renderRecipientQuestion(e){let r=e.recipient_question,n=r?Pn(this.hass,r):null;if(!r||!n)return c;let s=this._busy?"true":"false";return l`<div
      class="alert"
      role="group"
      aria-labelledby="recipient-question"
      data-recipient-question
    >
      <ha-icon icon="mdi:account-question-outline" aria-hidden="true"></ha-icon>
      <span class="grow">
        <strong id="recipient-question">${p(i.recipientQuestion,{name:n})}</strong>
        <span class="hint recipient-hint">${p(i.recipientQuestionHint,{name:n})}</span>
      </span>
      <button
        type="button"
        class="btn"
        data-recipient-yes
        aria-label=${p(i.recipientYesLabel,{name:n})}
        aria-disabled=${s}
        @click=${()=>this._answerRecipient(r,"yes")}
      >
        ${i.recipientYes}
      </button>
      <button
        type="button"
        class="btn"
        data-recipient-no
        aria-label=${p(i.recipientNoLabel,{name:n})}
        aria-disabled=${s}
        @click=${()=>this._answerRecipient(r,"no")}
      >
        ${i.recipientNo}
      </button>
    </div>`}_recipientFact(e){let r=e.recipient,n=r&&!e.restricted?Pn(this.hass,r):null;if(!r||!n)return null;let s=e.recipient_automatic?i.recipientAutomatic:i.recipientConfirmed;return l`<span data-recipient>${p(s,{name:n})}</span>${e.recipient_answerable?l` <button
            type="button"
            class="link-btn"
            data-recipient-not
            aria-disabled=${this._busy?"true":"false"}
            @click=${()=>this._answerRecipient(r,"no")}
          >
            ${p(i.recipientNotFor,{name:n})}
          </button>`:c}`}_answerRecipient(e,r){let n=this.hass,s=this._parcel;if(!n||!s||this._busy)return;let a=s.id;this.runAction(()=>L(n,"recipient",{parcel_id:a,person_id:e,answer:r}))}_testRow(e,r){let n=this._parcel;if(!n)return;let s={pick:{parcel_id:n.id,origin_id:e.lead},opener:r.currentTarget};this.dispatchEvent(new CustomEvent(Ts,{detail:s}))}_removeRow(e){let r=this.hass,n=this._parcel;if(!r||!n||this._busy)return;let s=n.id,a=null,o=!0;this._originNotice=null,this.runAction(async()=>{let d=await L(r,"origin/remove",{parcel_id:s,origin_id:e.lead});a=typeof d?.filtered_id=="string"?d.filtered_id:null,o=typeof d?.parcel_id=="string"},()=>{let d=a;this._originNotice={text:o?i.removedNotice:i.removedGoneNotice,undo:d===null?null:()=>this._restoreRow(d,s),show:null},o&&this._load(),this._focusOrigins()})}_restoreRow(e,r){let n=this.hass;if(!n||this._busy)return;let s=null,a=[];this.runAction(async()=>{let o=await L(n,"review/restore",{filtered_id:e});s=typeof o?.review_id=="string"?o.review_id:null;let d=o?.parcel_ids;a=Array.isArray(d)?d.filter(u=>typeof u=="string"):[]},()=>{let o=this._parcelId===r&&!this.snapshot?.parcels.some(u=>u.id===r),d=Bo({review:s,parcels:a},r,o);d.follow!==null&&(this._parcelId=d.follow,this._details=null,this._loadError=null,this._loadPrivate=!1),this._originNotice={text:gu[d.notice],undo:null,show:d.show},this._load(),this._focusOrigins()})}async _copy(e){let r=e.currentTarget,n=this._parcel?.tracking_number?.trim();if(!n)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(n),this._copyState="copied";return}catch{}let s=this.renderRoot.querySelector("#tracking-number");s?.focus(),s?.select();let a=!1;try{a=document.execCommand("copy")}catch{a=!1}this._copyState=a?"copied":"failed",a&&r.focus()}};O("parcels-details-dialog",mi);var fi=["all","active","recent","attention","completed"],Br={all:i.filterAll,active:i.filterActive,recent:i.filterRecent,attention:i.filterAttention,completed:i.filterCompleted},Yo={recent:i.filterRecentHint,attention:i.filterAttentionHint},zr="parcels-filter",Wr="parcels-filter-changed";function gi(t){return typeof t=="string"&&fi.includes(t)}function Qo(){try{return globalThis.localStorage??null}catch{return null}}function jr(t=Qo()){try{let e=t?.getItem(zr);return gi(e)?e:"all"}catch{return"all"}}function Zo(t,e=Qo(),r=globalThis.window??null){try{e?.setItem(zr,t)}catch{}r?.dispatchEvent(new CustomEvent(Wr,{detail:t}))}function vu(t,{today:e,timeZone:r}){let n=Me(e),s=ie(n,6),a=d=>d!==null&&k(d,n)>=0&&k(d,s)<=0;if(a(P(t.status_time,r))||a(P(t.delivered_at,r))||Le(t,{today:e,timeZone:r})?.kind==="late")return!0;let o=D(t);return o!==null&&k(o.start,s)<=0&&k(o.end,n)>=0}function Jo(t,e,r){switch(e){case"active":return at(t.status)&&!t.not_mine;case"attention":return!t.not_mine&&Ar(t,r);case"completed":return!at(t.status);case"recent":return vu(t,r);default:return!0}}function Xo(t,e,{today:r}){switch(e){case"active":return!je(t,r);case"completed":return je(t,r);case"attention":return!1;case"recent":{let n=Me(r);return k(t.day,n)>=0&&k(t.day,ie(n,6))<=0}default:return!0}}var _i=class extends q{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_returnId:{state:!0},_mode:{state:!0}};static styles=[N,Q,R`
      .facts {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 12px 0 0;
      }
      .facts > div {
        display: grid;
        grid-template-columns: minmax(6rem, 32%) minmax(0, 1fr);
        gap: 12px;
        align-items: baseline;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .facts .hint {
        margin-top: 2px;
      }
      .link {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-inline-start: 8px;
        --mdc-icon-size: 16px;
      }
      .emails .entry-meta {
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
      }
    `];constructor(){super(),this.snapshot=null,this.locale=pe(void 0),this._returnId=null,this._mode="view"}async open(e,r=null){this._returnId=e,this._mode="view",await this.showDialog(r)}dialogClosed(){this._returnId=null,this._mode="view"}canLightDismiss(){return this._mode==="view"&&!this._busy}get _return(){let e=this._returnId;return e===null?null:this.snapshot?.returns.find(r=>r.id===e)??null}renderContent(){let e=this._return,r=this.snapshot?.settings.today??"";return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?ve(e):i.returnDetails}
          </h2>
          ${e?this._renderBadges(e,r):c}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">${this._renderBody(e)}</div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      ${e?this._renderActions(e,r):c}
    `}_renderBadges(e,r){return l`<div class="dialog-badges">
      <span class="badge return">
        <ha-icon icon=${_t} aria-hidden="true"></ha-icon>${Ut(e,r)}
      </span>
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:c}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:c}
    </div>`}_renderBody(e){return e?this._mode==="remove"?l`<p>${i.removeReturnQuestion}</p>`:l`<p class="hint">${i.returnHint}</p>
      ${this._renderFacts(e)}`:l`<p class="empty">${i.returnNotFound}</p>`}_renderFacts(e){let r=this.locale,n=(h,f)=>l`<div><dt>${h}</dt><dd>${f}</dd></div>`,s=Fn(e.pickup_rule),a=e.restricted?null:T(e),o=e.restricted?null:U(e.tracking_url),d=e.tracking_number?.trim()??"",u=this._parcels(e);return l`<dl class="facts">
      ${e.pickup?n(i.pickup,l`${$(e.pickup,r)}${s?l`<div class="hint">${s}</div>`:c}`):c}
      ${e.picked_up?n(i.returnPickedUpAt,I(e.picked_up,r)):c}
      ${e.started?n(i.returnStartedDay,I(e.started,r)):c}
      ${a||o?n(i.returnCarrier,l`${a??""}${o?l`<a class="link" href=${o} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
      ${d?n(i.trackingNumber,d):c}
      ${e.order_numbers.length?n(i.orders,e.order_numbers.join(", ")):c}
      ${e.items.length?n(i.items,l`<ul>
              ${e.items.map(h=>l`<li>${h}</li>`)}
            </ul>`):c}
      ${u.length?n(i.returnSentBackFrom,l`<ul>
              ${u.map(h=>this._renderParcel(h))}
            </ul>`):c}
      ${e.emails.length?n(i.returnEmails,this._renderEmails(e)):c}
      ${e.restricted?c:n(i.returnId,e.id)}
    </dl>`}_parcels(e){let r=this.snapshot?.parcels??[];return e.parcel_ids.flatMap(n=>r.find(s=>s.id===n)??[])}_renderParcel(e){let r=x(e),n=e.delivered_undated?e.delivered_timeless&&le(e.delivered_at,this.locale,Re)||i.dateNotKnownInline:e.delivered_at?I(e.delivered_at,this.locale):"",s=[de(e.status),n].filter(Boolean).join(" \xB7 ");return e.restricted?l`<li>${r} · ${s}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-label=${p(i.showParcel,{name:r})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openParcel(e.id)}
      >
        ${r}</button
      > · ${s}
    </li>`}_renderEmails(e){let r=this.locale;return l`<ul class="emails">
      ${e.emails.map(n=>{let s=n.label.trim(),a=[n.time?I(n.time,r):"",We(n.source)].filter(Boolean).join(" \xB7 ");return l`<li>
          ${s?l`<div>${s}</div>`:c}
          <div class="entry-meta">${a}</div>
        </li>`})}
    </ul>`}_renderActions(e,r){let n=this._busy?"true":"false",s=!e.restricted&&this.snapshot?.settings.user_is_admin===!0;if(this._mode==="remove"&&s)return l`<div class="dialog-actions">
        <button type="button" class="btn" data-cancel @click=${this._backToView}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class="btn primary danger"
          aria-disabled=${n}
          @click=${this._remove}
        >
          ${i.removeReturn}
        </button>
      </div>`;let a=Sa(e,r),o=Ta(e,r);return!s&&!a&&!o?c:l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
      ${s?l`<button type="button" class="btn danger" data-mode="remove" @click=${this._startRemove}>
            ${i.removeReturn}
          </button>`:c}
      <span class="spacer"></span>
      ${o?l`<button
            type="button"
            class="btn"
            aria-label=${p(i.undoPickedUpLabel,{title:ve(e)})}
            aria-disabled=${n}
            @click=${()=>this._markPickedUp(!1)}
          >
            ${i.undo}
          </button>`:c}
      ${a?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${n}
            @click=${()=>this._markPickedUp(!0)}
          >
            <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markPickedUp}
          </button>`:c}
    </div>`}_markPickedUp(e){let r=this.hass,n=this._return;if(!r||!n)return;let s=e?"mark_return_picked_up":"undo_return_picked_up";this.runAction(()=>Se(r,s,{return_id:n.id}))}_startRemove(){this._mode="remove",this._error=null,this.focusAfterRender("[data-cancel]")}_backToView(){this._mode="view",this._error=null,this.focusAfterRender('[data-mode="remove"]')}_remove(){let e=this.hass,r=this._return;!e||!r||this.runAction(()=>L(e,"return/remove",{return_id:r.id}),()=>this.closeDialog())}_openParcel(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent($s,{detail:e})))}};O("parcels-return-dialog",_i);function qr(t,e,r){let n=t.get(e);return n==="pending"||n!==void 0&&n===r}function Kr(t,e,r){if(!e.size)return t;let n=t.filter(s=>!qr(e,s.id,r));return n.length===t.length?t:n}function bi(t,e){let r=new Map(t);for(let n of e)r.set(n,"pending");return r}function yi(t,e){let r=new Map(t);for(let n of e)r.delete(n);return r}function vi(t,e,r,n){let s=new Map(t);for(let a of e)r&&n(a)?s.set(a,r):s.delete(a);return s}function tl(t,e){let r=null;for(let[n,s]of t)s!=="pending"&&s!==e&&(r??=new Map(t),r.delete(n));return r??t}function rl(t,e,r){return t.find(n=>n.dataset.itemId===e.id)??(r===null?void 0:t.find(n=>n.dataset.boxMore===r))??t[Math.min(Math.max(e.index,0),t.length-1)]}function nl(t,e){if(t<=0)return null;let r=t===1?i.aiQueueOne:p(i.aiQueueMany,{count:t});if(e===null)return r;let n=Math.max(1,Math.round(e/60));return n<120?p(i.aiQueueMinutes,{queue:r,minutes:n}):p(i.aiQueueHours,{queue:r,hours:Math.round(n/60)})}function xt(t,e,r){return t<=0?null:t===1?e:p(r,{count:t})}function il(t){let e=[xt(t.added,i.trustAddedOne,i.trustAddedMany),xt(t.rechecking,i.trustRecheckOne,i.trustRecheckMany),xt(t.kept,i.trustKeptOne,i.trustKeptMany)].filter(r=>r!==null);return e.length?p(i.trustDoneWith,{domain:t.domain,parts:e.join(", ")}):p(i.trustDone,{domain:t.domain})}var el=3;function wu(t){return t.length<2?t[0]??"":p(i.listAnd,{list:t.slice(0,-1).join(", "),last:t.at(-1)??""})}function sl(t){if(t.count<=0)return null;let e=t.count===1?i.unreadOne:p(i.unreadMany,{count:t.count});if(!t.senders.length)return`${e}.`;let r=t.senders.slice(0,el),n=t.unnamed===1?i.unreadUnknownOne:i.unreadUnknownMany,s=t.senders.length>el?[...r,i.unreadOthers]:t.unnamed>0?[...r,n]:r;return p(i.unreadFrom,{unread:e,senders:wu(s)})}function al(t){let e=[xt(t.read,i.retryReadOne,i.retryReadMany),xt(t.failed,i.retryFailedOne,i.retryFailedMany),xt(t.gone,i.retryGoneOne,i.retryGoneMany)].filter(r=>r!==null);return e.length?p(i.retryDoneWith,{parts:e.join(", ")}):i.retryNothing}function ol(t){let e=[[i.checkHeaders,String(t.headers)]];return t.servers.length&&e.push([i.checkServers,t.servers.map(r=>r||i.checkNoServer).join(", ")]),t.originals>0&&e.push([i.checkOriginals,String(t.originals)]),t.used===null?(e.push([i.checkUsed,i.checkUsedNone]),e):(e.push([i.checkUsed,p(i.checkUsedHeader,{n:t.used+1})],["DKIM",t.dkim||i.checkNoResult],["DMARC",t.dmarc||i.checkNoResult],["SPF",t.spf||i.checkNoResult]),e)}function ll(t){let e=t.subject.trim();return e||(t.removed?i.removedFromParcel:i.noSubject)}var Gr="parcels-show-review";function dl(t=globalThis.window??null){if(!t)return!1;let e=new CustomEvent(Gr,{cancelable:!0});return t.dispatchEvent(e),e.defaultPrevented}var Vr="parcels-review-done";function cl(t,e=globalThis.window??null){if(!e)return!1;let r=t.parcels.length?[t,{...t,parcels:[]}]:[t];for(let n of r){let s=new CustomEvent(Vr,{detail:n,cancelable:!0});if(e.dispatchEvent(s),s.defaultPrevented)return!0}return!1}function ul(t){return t.review.length+t.merge_suggestions.length+(t.unread_emails.count>0?1:0)}var ku="parcels/subscribe",pl=[2e3,1e4,3e4,6e4,3e5],Yr=new Map,xu=0;function ml(t,e){try{t(e)}catch(r){console.error(r)}}function hl(t,e){t.state=e;for(let r of[...t.listeners.values()])ml(r,e)}function fl(t){try{t().catch(()=>{})}catch{}}function Zr(t){t.retryTimer!==void 0&&(clearTimeout(t.retryTimer),t.retryTimer=void 0)}function Qr(t){t.connection.removeEventListener("ready",t.onReady),t.connection.removeEventListener("disconnected",t.onDisconnected)}function $u(t){Zr(t);let e=pl[Math.min(t.retries,pl.length-1)]??3e5;t.retries+=1,t.retryTimer=setTimeout(()=>{t.retryTimer=void 0,wi(t)},e)}function wi(t){if(t.released||t.unsubscribe||t.pending||t.listeners.size===0)return;Zr(t);let e=++t.attempt,r=t.epoch,n=()=>!t.released&&t.attempt===e;t.pending=!0;let s;try{s=t.connection.subscribeMessage(a=>{n()&&(t.retries=0,hl(t,{snapshot:Oo(a),error:null}))},{type:ku},{resubscribe:!1})}catch(a){s=Promise.reject(a)}s.then(a=>{if(n()){t.pending=!1,t.unsubscribe=a;return}t.epoch===r&&fl(a),t.released&&t.attempt===e+1&&(t.pending=!1,Qr(t))},a=>{n()?(t.pending=!1,hl(t,{snapshot:t.state.snapshot,error:B(a)}),$u(t)):t.released&&t.attempt===e+1&&(t.pending=!1,Qr(t))})}function Su(t,e){if(!t.listeners.delete(e)||t.listeners.size>0)return;t.released=!0,t.attempt+=1,Zr(t),Yr.get(t.connection)===t&&Yr.delete(t.connection);let r=t.unsubscribe;t.unsubscribe=null,r&&fl(r),t.pending||Qr(t)}function Tu(t){let e={connection:t,listeners:new Map,state:{snapshot:null,error:null},epoch:0,attempt:0,unsubscribe:null,pending:!1,released:!1,retries:0,retryTimer:void 0,onReady:()=>{e.released||e.unsubscribe||(e.pending=!1,e.retries=0,wi(e))},onDisconnected:()=>{e.epoch+=1,e.attempt+=1,e.unsubscribe=null,e.pending=!1,Zr(e),e.released&&Qr(e)}};return e}function gl(t,e){let r=++xu,n=Yr.get(t);n?(n.listeners.set(r,e),(n.state.snapshot||n.state.error)&&ml(e,n.state)):(n=Tu(t),Yr.set(t,n),n.listeners.set(r,e),t.addEventListener("ready",n.onReady),t.addEventListener("disconnected",n.onDisconnected),wi(n));let s=n,a=!0;return()=>{a&&(a=!1,Su(s,r))}}var Jr=class{snapshot=null;error=null;_host;_connection=null;_unsubscribe=null;_hostConnected=!1;constructor(e){this._host=e,e.addController(this)}setConnection(e){e!==this._connection&&(this._release(),this._connection=e,this.snapshot=null,this.error=null,this._hostConnected&&this._subscribe(),this._host.requestUpdate())}hostConnected(){this._hostConnected=!0,this._subscribe()}hostDisconnected(){this._hostConnected=!1,this._release()}_subscribe(){!this._connection||this._unsubscribe||(this._unsubscribe=gl(this._connection,e=>{this.snapshot=e.snapshot??this.snapshot,this.error=e.error,this._host.requestUpdate()}))}_release(){let e=this._unsubscribe;this._unsubscribe=null,e?.()}};var Ru=1024*1024,Pu=/^parcels-sample-\d{4}-\d{2}-\d{2}\.eml$/,Eu={dmarc:"DMARC",dkim:"DKIM"},_l={not_configured:i.testAiNotConfigured,AITimeout:i.testAiTimeout,AIUnavailable:i.testAiUnavailable,AIRefused:i.testAiRefused,AIBadOutput:i.testAiBadOutput};function Qe(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)?t:null}function F(t){return typeof t=="string"&&t.trim()?t:null}function Xr(t){return Array.isArray(t)?t.filter(e=>typeof e=="string"&&e.trim()!==""):[]}function vl(t){return typeof t=="number"&&Number.isFinite(t)?t:null}function $t(t){return Array.isArray(t)?t.map(Qe).filter(e=>e!==null):[]}function xi(t,e){return Object.hasOwn(t,e)?t[e]??e:ot(e)}function Au(t){return{carrier:F(t.carrier),trackingNumber:F(t.tracking_number),kind:F(t.kind),etaStart:F(t.eta_start),etaEnd:F(t.eta_end),windowStart:F(t.window_start),windowEnd:F(t.window_end),pickupPoint:F(t.pickup_point),hasCode:t.has_code===!0,collectBy:F(t.collect_by),nextAttempt:F(t.next_attempt)}}function wl(t){let e=Qe(t);return!e||typeof e.kind!="string"?null:{reader:typeof e.reader=="string"?e.reader:"",kind:e.kind,confidence:vl(e.confidence),merchant:F(e.merchant),orderNumbers:Xr(e.order_numbers),items:Xr(e.items),recipient:F(e.recipient),shipments:$t(e.shipments).map(Au)}}function Cu(t){let e=Qe(t)??{};return{action:typeof e.action=="string"?e.action:"",reason:F(e.reason),shipments:$t(e.shipments).map(r=>({trackingNumber:F(r.tracking_number),parcels:$t(r.parcels).flatMap(n=>typeof n.id=="string"?[{id:n.id,title:F(n.title)}]:[])}))}}function Mu(t){let e=Qe(t);return e?{error:F(e.error),seconds:vl(e.seconds),reading:wl(e.reading),notes:Xr(e.notes)}:null}function Lu(t){let e=t?.reading;if(!e)return[];let r=[...e.orderNumbers,...e.shipments.flatMap(n=>n.trackingNumber?[n.trackingNumber]:[])];return[...new Set(r.filter(n=>n.length<=64))].slice(0,50)}function bl(t){let e=Qe(t),r=wl(e?.reading);if(!e||!r)return null;let n=Qe(e.why)??{},s=Qe(n.sender)??{};return{source:e.source==="file"?"file":"mailbox",checkedAs:e.checked_as==="google"||e.checked_as==="microsoft"?e.checked_as:null,subject:typeof e.subject=="string"?e.subject:"",sender:typeof e.sender=="string"?e.sender:"",received:F(e.received),text:typeof e.text=="string"?e.text:null,reading:r,why:{sender:{domain:typeof s.domain=="string"?s.domain:"",authenticated:s.authenticated===!0,known:s.known===!0,verified:s.verified===!0,shopify:s.shopify===!0,method:typeof s.method=="string"?s.method:"none",reason:F(s.reason)},notes:Xr(n.notes)},would:Cu(e.would),ai:Mu(e.ai)}}function Ou(t){let e=Qe(t);if(!e||typeof e.ok!="boolean")return null;let r=F(e.eml),n=e.ok&&r!==null,s=typeof e.filename=="string"&&Pu.test(e.filename)?e.filename:"parcels-sample.eml";return{ok:n,reason:n?null:F(e.reason),file:n&&r!==null?{filename:s,mime:"message/rfc822",content:r}:null,originalText:typeof e.original_text=="string"?e.original_text:"",sampleText:typeof e.sample_text=="string"?e.sample_text:"",replaced:$t(e.replaced).flatMap(a=>typeof a.kind=="string"&&typeof a.count=="number"?[{kind:a.kind,count:a.count,formats:$t(a.formats).flatMap(o=>typeof o.before=="string"&&typeof o.after=="string"?[{before:o.before,after:o.after}]:[])}]:[]),parts:$t(e.parts).slice(0,40).flatMap(a=>typeof a.type=="string"?[{type:a.type,bytes:typeof a.bytes=="number"?a.bytes:null,encoding:F(a.encoding),charset:F(a.charset),file:a.file===!0}]:[])}}function Nu(t){return[t.bytes===null?t.type:t.bytes===1?p(i.testSamplePartByte,{type:t.type}):p(i.testSamplePartBytes,{type:t.type,bytes:t.bytes}),t.encoding,t.charset,t.file?i.testSamplePartFile:null].filter(r=>!!r).join(", ")}function Iu(t){return!t||t==="none"?i.testReaderNone:t==="ai"?i.testReaderAi:T({carrier:t,carrier_name:null})??ot(t)}function Du(t){let e=t.domain||i.testNone,r=xi(Eu,t.method),n;return t.verified?n=p(i.testSenderVerified,{domain:e,method:r}):t.authenticated?n=p(i.testSenderUnknown,{domain:e,method:r}):n=p(i.testSenderUnverified,{domain:e,reason:Ft(t.reason??"not_aligned")}),t.shopify?[n,i.testSenderShopify]:[n]}function yl(t){return vr(t)??wr(t)??ot(t)}function Fu(t){let e=r=>Ft(t.reason??r);switch(t.action){case"apply":{if(!t.shipments.length)return[i.testWouldNothing];let r=t.shipments.length>1;return t.shipments.map(n=>{let s=n.parcels.map(o=>o.title??i.testWouldHidden),a=i.testWouldOwn;return s.length===1?a=p(i.testWouldJoin,{parcels:s[0]??""}):s.length>1&&(a=p(i.testWouldJoinMany,{parcels:s.join(", ")})),r&&n.trackingNumber?`${n.trackingNumber}: ${a}`:a})}case"review":return[p(i.testWouldReview,{reason:e("low_confidence")})];case"ai":return[p(i.testWouldAi,{reason:e("low_confidence")})];case"filtered":return[i.testWouldFiltered];case"ignore":return[t.reason==="ignored_sender"?i.testWouldIgnored:i.testWouldUnverified];case"not_parcel":return[i.testWouldNotParcel];case"refund":return[i.testWouldRefund];case"return":return[i.testWouldReturn];default:return[p(i.testWouldUnknown,{action:t.action||"?"})]}}function Hu(t){return Object.hasOwn(_l,t)?_l[t]??t:i.testAiFailed}function Uu(t,e){if(Math.round(t*10)===10)return i.testAiTimeOne;let r;try{r=new Intl.NumberFormat(e.language,{maximumFractionDigits:t<10?1:0}).format(t)}catch{r=String(Math.round(t))}return p(i.testAiTime,{seconds:r})}function Bu(t){let e=p(i.testSampleCount,{kind:xi(bs,t.kind),count:t.count}),r=[...new Set(t.formats.map(n=>p(i.testSampleFormats,n)))];return r.length?`${e} (${r.join(", ")})`:e}function zu(t,e="mailbox"){let r=e==="file"&&t&&Object.hasOwn(bn,t)?bn:vs,n=t&&Object.hasOwn(r,t)?r[t]:null;return n?`${i.testSampleRefused} ${n}`:i.testSampleRefused}async function Wu(t){let e=new Uint8Array(await t.arrayBuffer()),r="";for(let n=0;n<e.length;n+=32768)r+=String.fromCharCode(...e.subarray(n,n+32768));return btoa(r)}function J(t,e){return e?l`<dt>${t}</dt><dd>${e}</dd>`:c}var ki=class extends q{static properties={locale:{attribute:!1},_test:{state:!0},_fileName:{state:!0},_ai:{state:!0},_aiBusy:{state:!0},_aiError:{state:!0},_sample:{state:!0},_sampleBusy:{state:!0},_sampleError:{state:!0},_shareable:{state:!0},_outcome:{state:!0}};static styles=[N,Q,R`
      @media (min-width: 601px) and (min-height: 501px) {
        dialog {
          width: min(
            960px,
            calc(100vw - 32px - var(--parcels-inset-left) - var(--parcels-inset-right))
          );
        }
      }
      .dialog-content > p {
        margin: 0 0 12px;
      }
      section {
        margin-top: 16px;
      }
      .facts {
        display: grid;
        grid-template-columns: minmax(7rem, max-content) minmax(0, 1fr);
        gap: 4px 12px;
        margin: 0 0 8px;
        font-size: 0.875rem;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul,
      .lines {
        margin: 0;
        padding-inline-start: 18px;
      }
      .lines {
        font-size: 0.875rem;
        overflow-wrap: anywhere;
      }
      .sub-title {
        margin: 12px 0 4px;
        font-size: 0.8125rem;
        font-weight: 600;
        color: var(--secondary-text-color, #727272);
      }
      .status {
        margin: 8px 0 0;
      }
      .status:empty {
        margin: 0;
      }
      .alert {
        margin: 12px 0 0;
      }
      .compare {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }
      .compare section {
        margin-top: 4px;
      }
      @media (max-width: 700px) {
        .compare {
          grid-template-columns: minmax(0, 1fr);
        }
      }
      .mail-text {
        max-height: 40vh;
        overflow: auto;
        padding: 8px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 8px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        font-family: var(--code-font-family, ui-monospace, monospace);
        font-size: 0.8125rem;
        line-height: 1.4;
      }
      .row-actions {
        margin-top: 8px;
      }
      .read-text {
        margin-top: 8px;
      }
      .read-text summary {
        cursor: pointer;
      }
    `];_pick=null;_request=0;constructor(){super(),this.locale=pe(void 0),this._test=null,this._fileName=null,this._ai=null,this._aiBusy=!1,this._aiError=null,this._sample=null,this._sampleBusy=!1,this._sampleError=null,this._shareable=null,this._outcome="idle"}async open(e,r=null){this._reset(),this._pick=e,await this.showDialog(r),await this._load()}async openFile(e,r=null){if(this._reset(),this._fileName=e.name||null,await this.showDialog(r),e.size>Ru){this._error=i.testFileTooLarge;return}let n=this._request,s;try{s=await Wu(e)}catch{n===this._request&&this.isOpen&&(this._error=i.testFileUnreadable);return}n!==this._request||!this.isOpen||(this._pick={eml:s},await this._load())}dialogClosed(){this._reset()}_reset(){this._request+=1,this._pick=null,this._test=null,this._fileName=null,this._ai=null,this._aiBusy=!1,this._aiError=null,this._sample=null,this._sampleBusy=!1,this._sampleError=null,this._shareable=null,this._outcome="idle"}async _load(){let e=this.hass,r=this._pick;if(!e||!r||!this.isOpen)return;let n=this._request;try{let s=await L(e,"test_email",{...r});if(n!==this._request||!this.isOpen)return;this._test=bl(s),this._test===null&&(this._error=i.testEmailFailed)}catch(s){n===this._request&&this.isOpen&&(this._error=p(i.actionFailed,{message:B(s)}))}}async _readWithAi(){let e=this.hass,r=this._pick;if(!e||!r||this._aiBusy)return;let n=this._request;this._aiBusy=!0,this._aiError=null,this._ai=null;try{let s=await L(e,"test_email",{...r,use_ai:!0});if(n!==this._request||!this.isOpen)return;this._ai=bl(s)?.ai??null,this._ai===null&&(this._aiError=i.testAiFailed)}catch(s){n===this._request&&this.isOpen&&(this._aiError=p(i.actionFailed,{message:B(s)}))}finally{n===this._request&&(this._aiBusy=!1)}}async _makeSample(){let e=this.hass,r=this._pick;if(!e||!r||this._sampleBusy)return;let n=this._request;this._sampleBusy=!0,this._sampleError=null,this._sample=null,this._shareable=null,this._outcome="idle";try{let s=await L(e,"test_email/sample",{...r,numbers:Lu(this._ai)});if(n!==this._request||!this.isOpen)return;let a=Ou(s);this._sample=a,this._shareable=a?.file?fr(a.file):null,a===null&&(this._sampleError=i.testSampleRefused)}catch(s){n===this._request&&this.isOpen&&(this._sampleError=p(i.actionFailed,{message:B(s)}))}finally{n===this._request&&(this._sampleBusy=!1)}}_download(){let e=this._sample?.file;e&&(mr(e),this._outcome="downloaded")}async _share(){let e=this._sample?.file,r=this._shareable;if(!(!e||!r)){this._outcome="idle";try{await navigator.share({files:[r],title:e.filename}),this._outcome="shared"}catch(n){n instanceof DOMException&&n.name==="AbortError"||(this._outcome="share-failed")}}}renderContent(){let e=this._test,r=c;return e?r=this._renderTest(e):this._error||(r=l`<p class="hint" role="status">${i.testEmailLoading}</p>`),l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.testEmailTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p class="hint">${i.testEmailIntro}</p>
        ${r}
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      <div class="dialog-actions">
        <span class="spacer"></span>
        <button type="button" class="btn" data-autofocus @click=${this.closeDialog}>
          ${i.close}
        </button>
      </div>
    `}_renderTest(e){let r=e.why.notes;return l`<dl class="facts" data-email>
        <dt>${i.testSubject}</dt>
        <dd>${e.subject||i.testNone}</dd>
        <dt>${i.testFrom}</dt>
        <dd>${e.sender||i.testNone}</dd>
        ${J(i.testReceived,e.received?I(e.received,this.locale):null)}
      </dl>
      <p class="hint" data-source>${this._sourceText(e)}</p>
      <section aria-labelledby="test-reading-title">
        <h3 class="section-title" id="test-reading-title">${i.testReadingTitle}</h3>
        ${this._renderReading(e.reading,"parcels")}
        ${e.text===null?c:l`<details class="read-text" data-read-text>
              <summary>${i.testReadText}</summary>
              <p class="hint">${i.testReadTextHint}</p>
              ${e.text?l`<div
                    class="mail-text"
                    role="region"
                    tabindex="0"
                    aria-label=${i.testReadText}
                    data-text
                  >${e.text}</div>`:l`<p class="hint" data-text-empty>${i.testReadTextEmpty}</p>`}
            </details>`}
      </section>
      <section aria-labelledby="test-why-title">
        <h3 class="section-title" id="test-why-title">${i.testWhyTitle}</h3>
        <ul class="lines" data-why>
          ${Du(e.why.sender).map(n=>l`<li>${n}</li>`)}
        </ul>
        ${r.length?l`<p class="sub-title" id="test-notes-title">${i.testNotes}</p>
              <ul class="lines" aria-labelledby="test-notes-title" data-notes>
                ${r.map(n=>l`<li>${yl(n)}</li>`)}
              </ul>`:c}
      </section>
      <section aria-labelledby="test-would-title">
        <h3 class="section-title" id="test-would-title">${i.testWouldTitle}</h3>
        <ul class="lines" data-would>
          ${Fu(e.would).map(n=>l`<li>${n}</li>`)}
        </ul>
      </section>
      ${this._renderAi()} ${this._renderSample()}`}_sourceText(e){if(e.source==="mailbox")return i.testFromMailbox;let r=this._fileName?p(i.testFromFile,{name:this._fileName}):i.testFromAFile,n=e.checkedAs?p(i.testCheckedAs,{provider:e.checkedAs==="google"?i.testGmail:i.testOutlook}):i.testNotChecked;return`${r} ${n}`}_renderReading(e,r){let n=e.confidence===null?null:p(i.statsPercent,{percent:Math.round(e.confidence*100)});return l`<dl class="facts" data-reading=${r}>
        ${J(i.testReader,Iu(e.reader))}
        ${J(i.testKind,ze(e.kind))}
        ${J(i.testConfidence,n)} ${J(i.testShop,e.merchant)}
        ${J(i.testOrders,e.orderNumbers.join(", ")||null)}
        ${J(i.testRecipient,e.recipient?xi(ys,e.recipient):null)}
        ${e.items.length?l`<dt>${i.testItems}</dt>
              <dd>
                <ul>
                  ${e.items.map(s=>l`<li>${s}</li>`)}
                </ul>
              </dd>`:c}
      </dl>
      ${e.shipments.length?e.shipments.map((s,a)=>l`<p class="sub-title">${p(i.testShipment,{number:a+1})}</p>
                ${this._renderShipment(s)}`):l`<p class="hint">${i.testNoShipment}</p>`}`}_renderShipment(e){let r=this.locale,n=e.carrier?T({carrier:e.carrier,carrier_name:null})??ot(e.carrier):i.testNone,s=e.etaStart?M(e.etaStart,e.etaEnd??e.etaStart,r):null;return l`<dl class="facts">
      ${J(i.testCarrier,n)}
      ${J(i.testNumber,e.trackingNumber??i.testNone)}
      ${J(i.testStatus,e.kind?ze(e.kind):null)}
      ${J(i.testExpected,s)}
      ${J(i.testWindow,K(e.windowStart,e.windowEnd,r))}
      ${J(i.testPickupPoint,e.pickupPoint)}
      ${J(i.testCode,e.hasCode?i.testCodeFound:null)}
      ${J(i.testCollectBy,e.collectBy?$(e.collectBy,r):null)}
      ${J(i.testNextAttempt,e.nextAttempt?$(e.nextAttempt,r):null)}
    </dl>`}_renderAi(){let e=this._ai;return l`<section aria-labelledby="test-ai-title" data-ai-section>
      <h3 class="section-title" id="test-ai-title">${i.testAiTitle}</h3>
      <p class="hint" id="test-ai-hint">${i.testAiHint}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          data-ai
          aria-describedby="test-ai-hint"
          aria-disabled=${this._aiBusy?"true":"false"}
          @click=${this._readWithAi}
        >
          <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>${i.testAiRead}
        </button>
      </div>
      <p class="hint status" role="status" data-ai-status>${this._aiStatus()}</p>
      ${e?.reading?this._renderReading(e.reading,"ai"):c}
      ${e?.notes.length?l`<ul class="lines" data-ai-notes>
            ${e.notes.map(r=>l`<li>${yl(r)}</li>`)}
          </ul>`:c}
    </section>`}_aiStatus(){if(this._aiBusy)return i.testAiReading;if(this._aiError)return this._aiError;let e=this._ai;if(!e)return"";let r=e.seconds===null?"":Uu(e.seconds,this.locale),n="";return e.error?n=Hu(e.error):e.reading||(n=i.testAiRejected),[n,r].filter(Boolean).join(" ")}_renderSample(){let e=this._sample;return l`<section aria-labelledby="test-sample-title" data-sample-section>
      <h3 class="section-title" id="test-sample-title">${i.testSampleTitle}</h3>
      <p class="hint" id="test-sample-hint">${i.testSampleHint}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          data-sample
          aria-describedby="test-sample-hint"
          aria-disabled=${this._sampleBusy?"true":"false"}
          @click=${this._makeSample}
        >
          <ha-icon icon="mdi:incognito" aria-hidden="true"></ha-icon>${i.testSampleMake}
        </button>
      </div>
      <p class="hint status" role="status" data-sample-status>${this._sampleStatus()}</p>
      ${e&&!e.ok&&e.parts.length?l`<p class="sub-title" id="test-parts-title">${i.testSampleParts}</p>
            <ul class="lines" aria-labelledby="test-parts-title" data-parts>
              ${e.parts.map(r=>l`<li>${Nu(r)}</li>`)}
            </ul>`:c}
      ${e?.ok&&e.file?this._renderReview(e,e.file):c}
    </section>`}_sampleStatus(){if(this._sampleBusy)return i.testSampleMaking;if(this._sampleError)return this._sampleError;let e=this._sample;return e?e.ok?i.testSampleSame:zu(e.reason,this._test?.source??"mailbox"):""}_renderReview(e,r){return l`<div class="alert warning" data-sample-warning>
        <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${i.testSampleWarning}</span>
      </div>
      <!-- Each text is the region, named by its title: the sections only group,
           so no two landmarks share a name. -->
      <div class="compare">
        <section>
          <p class="sub-title" id="test-original-title">${i.testSampleOriginal}</p>
          <div
            class="mail-text"
            role="region"
            tabindex="0"
            aria-labelledby="test-original-title"
            data-original
          >${e.originalText}</div>
        </section>
        <section>
          <p class="sub-title" id="test-copy-title">${i.testSampleCopy}</p>
          <div
            class="mail-text"
            role="region"
            tabindex="0"
            aria-labelledby="test-copy-title"
            data-sample-text
          >${e.sampleText}</div>
        </section>
      </div>
      ${e.replaced.length?l`<p class="sub-title" id="test-replaced-title">${i.testSampleReplaced}</p>
            <ul class="lines" aria-labelledby="test-replaced-title" data-replaced>
              ${e.replaced.map(n=>l`<li>${Bu(n)}</li>`)}
            </ul>`:c}
      <div class="row-actions">
        ${this._shareable?l`<button type="button" class="btn" data-share @click=${this._share}>
              <ha-icon icon="mdi:share-variant" aria-hidden="true"></ha-icon>${i.testSampleShare}
            </button>`:c}
        <button type="button" class="btn primary" data-download @click=${this._download}>
          <ha-icon icon="mdi:download" aria-hidden="true"></ha-icon>${i.testSampleDownload}
        </button>
      </div>
      <p class="hint status" role="status" data-outcome>${this._outcomeText(r)}</p>`}_outcomeText(e){switch(this._outcome){case"downloaded":return p(i.testSampleDownloaded,{filename:e.filename});case"shared":return i.testSampleShared;case"share-failed":return i.testSampleShareFailed;default:return""}}};O("parcels-test-email-dialog",ki);var Gt=class extends xe{static properties={_actionError:{state:!0}};_snapshots=new Jr(this);_hass=void 0;_hassKey=null;_locale=null;_localeKey="";constructor(){super(),this._actionError=null}get hass(){return this._hass}set hass(e){this._hass=e,this._snapshots.setConnection(e?.connection??null),this.toggleAttribute("dark",e?.themes?.darkMode===!0);let r=JSON.stringify([e?.language,e?.locale?.language,e?.locale?.time_format,e?.locale?.time_zone,e?.config?.time_zone,e?.user?.is_admin,e?.themes?.darkMode]);r!==this._hassKey&&(this._hassKey=r,this.requestUpdate()),this.hassChanged()}hassChanged(){}get snapshot(){return this._snapshots.snapshot}get locale(){let e=this._snapshots.snapshot?.settings.time_zone,r=`${this._hassKey??""}|${e??""}`;return(!this._locale||r!==this._localeKey)&&(this._locale=pe(this._hass,e),this._localeKey=r),this._locale}async callService(e,r,n){let s=this._hass;if(!s)return!1;this._actionError=null;try{return await Se(s,e,r),!0}catch(a){return this._actionError=p(n,{message:B(a)}),!1}}renderBanners(){let{snapshot:e,error:r}=this._snapshots;return!r&&!this._actionError?c:l`<div class="banners">
      ${r?l`<div class="alert ${e?"warning":"error"}" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              ${p(e?i.refreshError:i.loadError,{message:r})}
            </span>
          </div>`:c}
      ${this._actionError?l`<div class="alert error" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._actionError}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissActionError}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}renderLoading(){return this._snapshots.error?c:l`<p class="empty" role="status">${i.loading}</p>`}showActionError(e){this._actionError=e}keepFocus(e){this.updateComplete.then(()=>{!this.shadowRoot?.activeElement&&ct()&&e()?.focus()})}renderTestEmailDialog(){return l`<parcels-test-email-dialog
      .hass=${this.hass}
      .locale=${this.locale}
    ></parcels-test-email-dialog>`}testEmailDialog(){return this.renderRoot.querySelector("parcels-test-email-dialog")}returnFocusTo(e){return()=>{(e?.isConnected?e:this.messageFocusTarget())?.focus()}}_dismissActionError(){this._actionError=null,this.keepFocus(()=>this.messageFocusTarget())}},Ze=class extends Gt{static properties={_busyParcels:{state:!0},_filter:{state:!0},_announcement:{state:!0}};_focusedParcel=null;_focusedReturn=null;constructor(){super(),this._busyParcels=new Set,this._filter=jr(),this._announcement=""}setAppearance(e){e==="plain"?this.setAttribute("appearance","plain"):this.removeAttribute("appearance")}connectedCallback(){super.connectedCallback(),this._filter=jr(),window.addEventListener(Wr,this._onFilterEvent),window.addEventListener("storage",this._onStorage),window.addEventListener("location-changed",this._onLocationChanged),window.addEventListener("popstate",this._onLocationChanged),window.addEventListener(Vr,this._onReviewDone)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(Wr,this._onFilterEvent),window.removeEventListener("storage",this._onStorage),window.removeEventListener("location-changed",this._onLocationChanged),window.removeEventListener("popstate",this._onLocationChanged),window.removeEventListener(Vr,this._onReviewDone)}setFilter(e){this._filter=e,Zo(e)}filterParcels(e,r){let n=this._filter;if(n==="all")return r;let s={today:e.settings.today,timeZone:e.settings.time_zone};return r.filter(a=>Jo(a,n,s))}filterReturns(e,r){let n=this._filter;if(n==="all")return r;let s={today:e.settings.today};return r.filter(a=>Xo(a,n,s))}_candidates=null;possiblyFor(e){let r=this.snapshot;if(!r)return null;this._candidates?.snapshot!==r&&(this._candidates={snapshot:r,map:_a(r.merge_suggestions)});let n=this._candidates.map,s=new Set(e.map(o=>o.id)),a=new Map;for(let o of e)for(let d of n.get(o.id)??[])s.has(d.id)||a.set(d.id,d);return a.size?io([...a.values()]):null}_onFilterEvent=e=>{let r=e.detail;gi(r)&&(this._filter=r)};_onStorage=e=>{(e.key===null||e.key===zr)&&(this._filter=jr())};_onLocationChanged=()=>{this._openLinked()};_openLinked(){let e=this.snapshot;if(!e||!this.isConnected)return;let{pathname:r,search:n,hash:s}=window.location,a=So(n);if(a===n)return;window.history.replaceState(window.history.state,"",`${r}${a}${s}`);let o=$o(n);if(o?.kind==="parcel"){let d=e.parcels.find(u=>u.id===o.id);d&&this.openDetails(d,null)}else if(o?.kind==="return"){let d=e.returns.find(u=>u.id===o.id);d&&this.openReturn(d,null)}}willUpdate(e){super.willUpdate(e);let r=this.shadowRoot?.activeElement,n=r instanceof HTMLElement?r.closest(".chip"):null,s=r instanceof HTMLElement?r.closest("[data-not-mine]"):null;this._focusedParcel=n?.dataset.parcelId??s?.dataset.notMine??null,this._focusedReturn=n?.dataset.returnId??null}updated(e){super.updated(e),this._restoreFocus(),this._openLinked()}_restoreFocus(){let e=this._focusedParcel,r=this._focusedReturn;if(this._focusedParcel=null,this._focusedReturn=null,this.shadowRoot?.activeElement||!ct())return;let n=e!==null?Nr(e):r!==null?ni(r):null;n&&this.renderRoot.querySelector(n)?.focus()}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback], button.chip-main")}messageFocusTarget(){return this.renderRoot.querySelector("h2.title")??this.focusFallback()}_onReviewDone=e=>{let r=e.detail;if(e.defaultPrevented||this.hidden||!this.isConnected||!this.snapshot||!r)return;let n=null;if(r.parcels.length){for(let s of r.parcels)if(n=this.renderRoot.querySelector(Nr(s)),n)break}else n=this.renderRoot.querySelector("h2.title")??this.focusFallback();n&&(n.focus(),this.shadowRoot?.activeElement===n&&(e.preventDefault(),r.message&&this.announce(r.message)))};announce(e){this._announcement="",this.updateComplete.then(()=>{this._announcement=e})}renderAnnouncement(){return l`<div class="sr-only" role="status">${this._announcement}</div>`}openDetails=(e,r,n={})=>{this.renderRoot.querySelector("parcels-details-dialog")?.open(e.id,()=>{(r?.isConnected?r:this.renderRoot.querySelector(Nr(e.id))??this.focusFallback())?.focus()},n)};addNumber=(e,r)=>{this.openDetails(e,r,{mode:"number"})};openReturn=(e,r)=>{this.renderRoot.querySelector("parcels-return-dialog")?.open(e.id,()=>{(r?.isConnected?r:this.renderRoot.querySelector(ni(e.id))??this.focusFallback())?.focus()})};undoMerge=e=>{this._parcelAction(e.id,"undo_merge",{parcel_id:e.id,by_hand:!1},i.undoFailed)};keepMerge=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_merge:!0},i.keepFailed)};undoInferred=e=>{this._parcelAction(e.id,"undo_delivery",{parcel_id:e.id},i.undoInferredFailed)};keepInferred=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_delivery:!0},i.keepInferredFailed)};renderDetailsDialog(){return l`<parcels-details-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-return=${this._onOpenReturn}
      @parcels-test-email=${this._onTestEmail}
    ></parcels-details-dialog>${this.renderTestEmailDialog()}`}_onTestEmail(e){let{pick:r,opener:n}=e.detail;this.testEmailDialog()?.open(r,this.returnFocusTo(n))}renderReturnDialog(){return l`<parcels-return-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-parcel=${this._onOpenParcel}
    ></parcels-return-dialog>`}_opener(){let e=this.shadowRoot?.activeElement;return e instanceof HTMLElement?e:this.focusFallback()}_onOpenParcel(e){let r=this.snapshot?.parcels.find(s=>s.id===e.detail),n=this._opener();r&&n&&this.openDetails(r,n)}_onOpenReturn(e){let r=this.snapshot?.returns.find(s=>s.id===e.detail),n=this._opener();r&&n&&this.openReturn(r,n)}async _parcelAction(e,r,n,s){if(!this._busyParcels.has(e)){this._busyParcels=new Set([...this._busyParcels,e]);try{await this.callService(r,n,s)}finally{let a=new Set(this._busyParcels);a.delete(e),this._busyParcels=a}}}_onDialogError(e){this.showActionError(e.detail)}};function ct(){let t=document.activeElement;return!t||t===document.body}function en(t){if(typeof t!="object"||t===null||Array.isArray(t))throw new Error(i.configInvalid);return t}function tn(t){let e=t.title;if(e!=null){if(typeof e!="string")throw new Error(i.configTitle);return e.trim()}}function rn(t){return typeof t.type=="string"?t.type:""}function kl(t){let e=t.appearance??"card";if(e!=="card"&&e!=="plain")throw new Error(i.configAppearance);return e}function $i(t){let e=en(t),r=e.show_archived??!0;if(typeof r!="boolean")throw new Error(i.configShowArchived);return{type:rn(e),title:tn(e),show_archived:r}}function Si(t){let e=en(t);return{type:rn(e),title:tn(e),appearance:kl(e)}}function Ti(t){let e=en(t);return{type:rn(e),title:tn(e)}}var ju=/^person\.[a-z0-9_]+$/;function Ri(t){let e=en(t),r=e.person??null;if(r!==null&&(typeof r!="string"||!ju.test(r)))throw new Error(i.configPerson);let n=e.hide_when_empty??!0;if(typeof n!="boolean")throw new Error(i.configHideWhenEmpty);return{type:rn(e),title:tn(e),person:r,hide_when_empty:n,appearance:kl(e)}}function Je(t,e){return t===void 0?e:t||null}var qu=600,Ku=616,Gu={weekday:"short"},Vu={day:"numeric"},Yu={weekday:"long",day:"numeric",month:"long"},Qu={weekday:"long",day:"numeric",month:"short"},Pi=class extends Ze{static properties={_config:{state:!0},_weekOffset:{state:!0},_narrow:{state:!0},_refreshing:{state:!0}};static styles=[N,ht,R`
      .heading {
        flex: 1 1 12rem;
        min-width: 0;
      }
      .range {
        margin: 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .title + .range {
        margin-top: 2px;
      }
      .attention {
        margin: 2px 0 0;
        font-size: 0.875rem;
        color: var(--primary-text-color, #212121);
      }
      .attention .link-btn {
        color: inherit;
      }
      .attention .link-btn:first-child {
        margin-inline-start: -4px;
      }
      .attention .attention-link,
      .day.late-group .day-label {
        /* As the chips' "Late" line: at least 4.5:1, light and dark. */
        color: color-mix(in srgb, var(--error-color, #db4437) 40%, var(--primary-text-color, #212121));
      }
      .controls {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 4px 8px;
      }
      .nav {
        display: flex;
        align-items: center;
        gap: 2px;
      }
      .spin {
        animation: spin 1s linear infinite;
      }
      @keyframes spin {
        to {
          transform: rotate(360deg);
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .spin {
          animation: none;
        }
      }

      .grid {
        display: grid;
        row-gap: 6px;
        padding: 4px 12px 16px;
      }
      .day-bg {
        grid-row: 1 / -1;
        border-inline-start: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .day-bg:first-child {
        border-inline-start-color: transparent;
      }
      .day-bg.today {
        border-radius: 8px;
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-head {
        grid-row: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 2px;
        min-width: 0;
        padding: 6px 0 2px;
        font-size: 0.75rem;
        color: var(--secondary-text-color, #727272);
      }
      .day-head .dow {
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .day-head .dom {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 28px;
        height: 28px;
        border-radius: 14px;
        color: var(--primary-text-color, #212121);
        font-size: 0.9375rem;
        font-weight: 500;
      }
      .day-head.today .dow {
        color: var(--primary-color, #03a9f4);
        font-weight: 600;
      }
      .day-head.today .dom {
        background: var(--primary-color, #03a9f4);
        color: var(--text-primary-color, #fff);
      }
      .grid .chip {
        align-self: start;
        margin: 0 3px;
      }
      .grid .chip.cont-before {
        margin-inline-start: 0;
      }
      .grid .chip.cont-after {
        margin-inline-end: 0;
      }
      .week-empty {
        grid-column: 1 / -1;
        grid-row: 2;
        margin: 0;
        padding: 16px 0;
        color: var(--secondary-text-color, #727272);
        text-align: center;
      }
      .week-empty.stacked {
        padding: 8px 16px;
      }
      .later {
        margin: 0;
        padding: 4px 16px 12px;
        font-size: 0.875rem;
      }
      .filters {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        padding: 0 16px 8px;
      }

      .days {
        display: flex;
        flex-direction: column;
        gap: 2px;
        margin: 0;
        padding: 4px 12px 16px;
        list-style: none;
      }
      .day {
        display: flex;
        flex-direction: column;
        gap: 6px;
        padding: 8px;
        border-radius: 8px;
      }
      .day.compact {
        flex-direction: row;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        padding: 4px 8px;
      }
      .day.today {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-label {
        display: flex;
        align-items: center;
        gap: 6px;
        margin: 0;
        font-size: 0.875rem;
        font-weight: 500;
      }
      .day.compact .day-label {
        font-weight: 400;
        color: var(--secondary-text-color, #727272);
      }
      .day.compact .muted {
        font-size: 0.8125rem;
      }
      .day.today .day-label {
        color: var(--primary-color, #03a9f4);
      }
      .day-chips {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
    `];_resizeObserver=null;_resizeFrame=0;_layoutCache=null;_attentionCache=null;constructor(){super(),this._config=$i({}),this._weekOffset=0,this._narrow=!1,this._refreshing=!1}static getStubConfig(){return{}}setConfig(e){this._config=$i(e)}getCardSize(){let e=this._layout();if(!e)return 4;if(this._narrow){let r=e.perDay.reduce((s,a)=>s+a.length,0);return 9+(e.items.some(qe)?1:0)+r}return 3+Math.max(1,e.lanes)}getGridOptions(){return{columns:"full",rows:"auto",min_columns:6}}connectedCallback(){super.connectedCallback(),typeof ResizeObserver<"u"&&(this._resizeObserver??=new ResizeObserver(e=>{let r=e[e.length-1]?.contentRect.width??0;cancelAnimationFrame(this._resizeFrame),this._resizeFrame=requestAnimationFrame(()=>this._measure(r))}),this._resizeObserver.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._resizeObserver?.disconnect(),cancelAnimationFrame(this._resizeFrame)}firstUpdated(e){super.firstUpdated(e),this._measure(this.getBoundingClientRect().width)}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback]")}_measure(e){e<=0||(e<qu?this._narrow=!0:e>=Ku&&(this._narrow=!1))}_monday(e){return ie(Me(e.settings.today),7*this._weekOffset)}_layout(){let e=this.snapshot;if(!e)return null;let r=this._monday(e),n=this._config.show_archived,s=this._filter,a=this._layoutCache;if(a&&a.snapshot===e&&a.monday===r&&a.showArchived===n&&a.filter===s)return a.layout;let o=Da(this.filterParcels(e,e.parcels),r,{today:e.settings.today,timeZone:e.settings.time_zone},{showArchived:n},this.filterReturns(e,e.returns)),d=Ge(o.items.flatMap(u=>u.type==="parcel"?[{parcel:u.parcel,members:u.members}]:[]));return this._layoutCache={snapshot:e,monday:r,showArchived:n,filter:s,layout:o,tags:d},o}render(){let e=this.snapshot,r=this._layout(),n=Je(this._config.title,i.defaultWeekTitle),s=r?M(r.start,r.end,this.locale,Us):"";return l`<ha-card>
        <div class="header">
          <div class="heading">
            ${n?l`<h2 class="title" tabindex="-1">${n}</h2>`:c}
            ${s?l`<p class="range" aria-live="polite">${s}</p>`:c}
            ${e?this._renderAttention(e):c}
          </div>
          <div class="controls">
            <div class="nav" role="group" aria-label=${i.weekNavigation}>
              <button
                type="button"
                class="icon-btn"
                aria-label=${i.previousWeek}
                title=${i.previousWeek}
                @click=${this._previousWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-left" aria-hidden="true"></ha-icon>
              </button>
              <button type="button" class="btn" title=${i.goToToday} @click=${this._thisWeek}>
                ${i.today}
              </button>
              <button
                type="button"
                class="icon-btn"
                aria-label=${i.nextWeek}
                title=${i.nextWeek}
                @click=${this._nextWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-right" aria-hidden="true"></ha-icon>
              </button>
            </div>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.refresh}
              title=${i.refresh}
              aria-disabled=${this._refreshing?"true":"false"}
              @click=${this._refresh}
            >
              <ha-icon
                class=${this._refreshing?"spin":""}
                icon="mdi:refresh"
                aria-hidden="true"
              ></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.searchParcels}
              title=${i.searchParcels}
              aria-haspopup="dialog"
              data-search
              @click=${this._openSearch}
            >
              <ha-icon icon="mdi:magnify" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.calendarFeed}
              title=${i.calendarFeed}
              aria-haspopup="dialog"
              data-calendar-feed
              @click=${this._openFeed}
            >
              <ha-icon icon="mdi:calendar-export" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.exportParcels}
              title=${i.exportParcels}
              aria-haspopup="dialog"
              data-export
              @click=${this._openExport}
            >
              <ha-icon icon="mdi:file-download-outline" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.statistics}
              title=${i.statistics}
              aria-haspopup="dialog"
              data-statistics
              @click=${this._openStatistics}
            >
              <ha-icon icon="mdi:chart-box-outline" aria-hidden="true"></ha-icon>
            </button>
            <button type="button" class="btn" data-focus-fallback @click=${this._openAdd}>
              <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>${i.addParcel}
            </button>
          </div>
        </div>
        ${this._renderFilters()} ${this.renderBanners()}
        ${e&&r?l`${this._narrow?this._renderStacked(e,r,s):this._renderGrid(e,r,s)}${this._renderLater(e,r)}${this._renderNotMine(e,r)}`:l`<div class="content">${this.renderLoading()}</div>`}
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}
      <parcels-add-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-add-dialog>
      <parcels-feed-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-feed-dialog>
      <parcels-search-dialog
        .parcels=${e?.parcels??[]}
        .locale=${this.locale}
        .timeZone=${e?.settings.time_zone??"UTC"}
        .onOpen=${this.openDetails}
      ></parcels-search-dialog>
      <parcels-export-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-export-dialog>
      <parcels-stats-dialog
        .hass=${this.hass}
        .locale=${this.locale}
        @parcels-error=${this._onAddError}
      ></parcels-stats-dialog>`}_renderAttention(e){let r=this._attentionCount(e),n=e.settings.user_is_admin?ul(e):e.merge_suggestions.length;if(r===0&&n===0)return c;let s=r?l`<button
          type="button"
          class="link-btn attention-link"
          title=${i.attentionLabel}
          @click=${this._showAttention}
        >
          ${r===1?i.attentionOne:p(i.attentionMany,{count:r})}
        </button>`:c,a=n?l`<button
          type="button"
          class="link-btn"
          title=${i.attentionReviewLabel}
          @click=${this._showReview}
        >
          ${n===1?i.attentionReviewOne:p(i.attentionReview,{count:n})}
        </button>`:c,o=r&&n?l`<span aria-hidden="true"> · </span>`:c;return l`<p class="attention">${s}${o}${a}</p>`}_attentionCount(e){let r=this._attentionCache;if(r&&r.snapshot===e)return r.count;let n={today:e.settings.today,timeZone:e.settings.time_zone},s=Ha(e.parcels,n);return this._attentionCache={snapshot:e,count:s},s}_showAttention(){this.setFilter("attention"),this._thisWeek(),this._focusAttention()}_focusAttention(){this.updateComplete.then(()=>{let e=this.renderRoot.querySelector(".chip.attention");e?.scrollIntoView?.({block:"nearest"}),e?.querySelector("button.chip-main")?.focus({preventScroll:!0})})}_renderLater(e,r){if(this._filter!=="attention")return c;let n={today:e.settings.today,timeZone:e.settings.time_zone},s=Ua(e.parcels,r.end,n);if(!s)return c;let{count:a,first:o}=s,d=ee(Me(e.settings.today),Me(o))/7;return l`<p class="later">
      <button
        type="button"
        class="link-btn"
        title=${i.attentionLaterLabel}
        @click=${()=>this._showWeek(d)}
      >
        ${a===1?i.attentionLaterOne:p(i.attentionLater,{count:a})}
      </button>
    </p>`}_renderNotMine(e,r){let n={today:e.settings.today,timeZone:e.settings.time_zone},s=Fa(e.parcels,r.start,n);return s.length?l`<p class="later not-mine">
      ${i.notMineLine}
      ${H(s,a=>a.id,(a,o)=>{let d=x(a);return l`${o?l`<span aria-hidden="true"> · </span>`:c}<button
              type="button"
              class="link-btn"
              title=${i.notMineOpenTitle}
              aria-label=${p(i.notMineOpenLabel,{title:d})}
              data-not-mine=${a.id}
              @click=${u=>this.openDetails(a,u.currentTarget)}
            >
              ${d}
            </button>`})}
    </p>`:c}_showWeek(e){this._weekOffset=e,this._focusAttention()}_showReview(){dl()||this.showActionError(i.reviewCardMissing)}_renderGrid(e,r,n){let s=this.locale,a=e.settings.today,o=r.items.length===0,u={"grid-template-columns":r.busy.map(h=>h||o?"minmax(0, 1fr)":"minmax(0, 0.6fr)").join(" "),"grid-template-rows":`auto repeat(${Math.max(1,r.lanes)}, auto)`};return l`<div
      class="grid"
      role="group"
      aria-label=${p(i.weekOf,{range:n})}
      style=${oe(u)}
    >
      ${r.days.map((h,f)=>l`<div
            class="day-bg ${h===a?"today":""}"
            style=${oe({"grid-column":String(f+1)})}
            aria-hidden="true"
          ></div>`)}
      ${r.days.map((h,f)=>l`<div
            class="day-head ${h===a?"today":""}"
            style=${oe({"grid-column":String(f+1)})}
            aria-current=${h===a?"date":c}
          >
            <span class="dow" aria-hidden="true">${$(h,s,Gu)}</span>
            <span class="dom" aria-hidden="true">${$(h,s,Vu)}</span>
            <span class="sr-only">${$(h,s,Yu)}</span>
          </div>`)}
      ${o?l`<p class="week-empty">${this._emptyText()}</p>`:c}
      ${H(r.items,Er,h=>this._chip(h,!1,{"grid-column":`${h.startCol+1} / ${h.endCol+2}`,"grid-row":String(h.lane+2)}))}
    </div>`}_renderStacked(e,r,n){let s=this.locale,a=e.settings.today,o=this._filter!=="all"&&r.items.length===0;return l`${o?l`<p class="week-empty stacked">${this._emptyText()}</p>`:c}
      <ol class="days" aria-label=${p(i.weekOf,{range:n})}>
      ${r.days.map((d,u)=>{let h=r.perDay[u]??[],f=h.filter(qe),m=f.length?h.filter(y=>!qe(y)):h,g=d===a;return l`${f.length?this._renderLateGroup(f,u,d):c}<li
          class="day ${m.length?"":"compact"} ${g?"today":""}"
          aria-current=${g?"date":c}
        >
          <p class="day-label">
            ${$(d,s,Qu)}${g?l`<span class="badge info">${i.todayTag}</span>`:c}
          </p>
          ${m.length?l`<ul class="day-chips">
                ${H(m,Er,y=>l`<li>${this._chip(y,!0,void 0,u,d)}</li>`)}
              </ul>`:l`<span class="muted">${i.noDeliveriesThisDay}</span>`}
        </li>`})}
    </ol>`}_renderLateGroup(e,r,n){return l`<li class="day late-group">
      <p class="day-label">${i.lateGroup}</p>
      <ul class="day-chips">
        ${H(e,Er,s=>l`<li>${this._chip(s,!0,void 0,r,n)}</li>`)}
      </ul>
    </li>`}_chip(e,r,n,s,a){if(e.type==="return")return Ir(e.ret,{locale:this.locale,today:this.snapshot?.settings.today??"",position:n,onOpen:this.openReturn});let o=e.continuesBefore&&(!r||s===e.startCol),d=e.continuesAfter&&(!r||s===e.endCol),u=this.snapshot?.settings,h=a===void 0||!u?e.riders:e.riders.filter(f=>Hn(f,u.today,u.time_zone)===a);return kt(e.parcel,{locale:this.locale,placement:e.placement,continuesBefore:o,continuesAfter:d,showRange:r,members:e.members,riders:h,possibly:e.riders.length?null:this.possiblyFor(e.members),tag:this._layoutCache?.tags.get(e.parcel.id)??null,busy:e.members.some(f=>this._busyParcels.has(f.id)),position:n,onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}_renderFilters(){return l`<div class="filters" role="group" aria-label=${i.filterLabel}>
      ${fi.map(e=>l`<button
            type="button"
            class="filter-btn"
            aria-pressed=${this._filter===e?"true":"false"}
            title=${Yo[e]??c}
            @click=${()=>this.setFilter(e)}
          >
            ${Br[e]}
          </button>`)}
    </div>`}_emptyText(){return this._filter==="all"?i.noDeliveriesThisWeek:i.filterEmptyWeek}_previousWeek(){this._weekOffset-=1}_nextWeek(){this._weekOffset+=1}_thisWeek(){this._weekOffset=0}async _refresh(){if(!this._refreshing){this._refreshing=!0;try{await this.callService("refresh",{},i.refreshFailed)}finally{this._refreshing=!1}}}_openAdd(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-add-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openFeed(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-feed-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openSearch(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-search-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openExport(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-export-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openStatistics(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-stats-dialog")?.open(()=>{r.isConnected&&r.focus()})}_onAddError(e){this.showActionError(e.detail)}};O("parcels-week-card",Pi);Ue("parcels-week-card",i.weekCardName,i.weekCardDescription);var Ei=class extends Ze{static properties={_config:{state:!0}};static styles=[N,ht,hr,R`
      .list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .content:focus {
        outline: none;
      }
      .filter-note {
        margin: 0 0 8px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
    `];_listCache=null;constructor(){super(),this._config=Si({})}static getStubConfig(){return{}}setConfig(e){this._config=Si(e),this.setAppearance(this._config.appearance)}getCardSize(){let e=this._list()?.boxes;return e?1+Math.max(1,e.length):3}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}focusFallback(){return this.renderRoot.querySelector("button.chip-main")??this.renderRoot.querySelector(".content")}_list(){let e=this.snapshot;if(!e)return null;let r=this._filter,n=this._listCache;if(n?.snapshot===e&&n.filter===r)return n;let s=pa(e.parcels),a=this.filterParcels(e,s),{today:o,time_zone:d}=e.settings,u=ft(a.filter(g=>!me(g))),h=a.filter(me),{riders:f,folded:m}=yt(u,h,(g,y)=>y===o,o,d);return this._listCache={snapshot:e,filter:r,boxes:[...u.map((g,y)=>({...g,riders:f[y]??[]})),...ft(h.filter(g=>!m.has(g.id))).map(g=>({...g,riders:[]}))],hidden:s.length-a.length},this._listCache}render(){let e=this._list(),r=Je(this._config.title,i.defaultListTitle);return l`<ha-card>
        ${r?l`<div class="header"><h2 class="title" tabindex="-1">${r}</h2></div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderList(e.boxes,e.hidden):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderFilterNote(e){return e===0||this._filter==="all"?c:l`<p class="filter-note">
      ${p(i.filterNote,{filter:Br[this._filter]})} ·
      <button type="button" class="link-btn" @click=${this._showAll}>${i.filterShowAll}</button>
    </p>`}_showAll=()=>{this.setFilter("all")};_renderList(e,r){if(!e.length)return l`${this._renderFilterNote(r)}
        <p class="empty">${r>0?i.noUndatedMatch:i.noUndatedParcels}</p>`;let n=this.locale,s=Ge(e);return l`${this._renderFilterNote(r)}
      <ul class="list">
      ${H(e,a=>a.parcel.id,({parcel:a,members:o,riders:d})=>l`<li>
            ${kt(a,{locale:n,showStatus:!0,showEstimate:!0,statusIcon:this._config.appearance==="plain",members:o,riders:d,possibly:this.possiblyFor(o),tag:s.get(a.id)??null,busy:o.some(u=>this._busyParcels.has(u.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
          </li>`)}
    </ul>`}};O("parcels-list-card",Ei);Ue("parcels-list-card",i.listCardName,i.listCardDescription);function Zu(t){let{owners:e,recipient:r}=t;return t.private?e:r&&!e.includes(r)?[...e,r]:e}function xl(t,e){return e===null||t.length===0||t.includes(e)}function $l(t){return t.window_start??t.window_end??"~"}function Xe(t,e){return t<e?-1:t>e?1:0}function Ju(t,e){return+(e.placement.kind==="late")-+(t.placement.kind==="late")||Xe($l(t.parcel),$l(e.parcel))||Xe(x(t.parcel).toLowerCase(),x(e.parcel).toLowerCase())||Xe(t.parcel.id,e.parcel.id)}function Xu(t,e,r){if(!re(t)||gt(t))return null;let n=D(t),s=P(t.status_time,r),a=t.status==="attempted"?t.next_attempt:null,o={parcel:t,from:null,windowStart:null,windowEnd:null,attempt:!1,more:0};if(a&&(!n||!s||k(n.end,s)<=0))return k(a,e)>0?{...o,day:a,attempt:!0}:null;if(!n||k(n.end,e)<=0)return null;let d=n.start===n.end;return{...o,day:n.end,from:d?null:n.start,windowStart:d?t.window_start:null,windowEnd:d?t.window_end:null}}function ep(t,e,r){let n=t.map(o=>Xu(o,e,r)).filter(o=>o!==null).sort((o,d)=>k(o.day,d.day)||Xe(o.windowStart??o.windowEnd??"~",d.windowStart??d.windowEnd??"~")||Xe(x(o.parcel).toLowerCase(),x(d.parcel).toLowerCase())||Xe(o.parcel.id,d.parcel.id)),s=n[0];if(!s)return null;let a=new Set(n.filter(o=>o.day===s.day).map(o=>o.parcel.shipment_group??o.parcel.id));return{...s,more:a.size-1}}function Sl(t,e){return t!==null&&k(t.from,e)<=0&&k(t.to,e)>=0}function Tl(t,e){let{today:r,time_zone:n}=t.settings,s={today:r,timeZone:n},a=t.parcels.filter(_=>!_.archived&&xl(Zu(_),e)),o=new Map,d=[],u=[];for(let _ of a){let b=_.status==="out_for_delivery"&&P(_.status_time,n)===r,C=Le(_,s);b&&!Sl(C,r)&&(C={kind:"eta",from:r,to:r}),Sl(C,r)&&(b||C.kind!=="eta"||C.to===r)?(o.set(_.id,C),d.push(_)):u.push(_)}let h=ft(d.filter(_=>!me(_))),f=d.filter(me),{riders:m,folded:g}=yt(h,f,(_,b)=>b===r,r,n),y=[...h.map((_,b)=>({..._,riders:m[b]??[]})),...ft(f.filter(_=>!g.has(_.id))).map(_=>({..._,riders:[]}))].map(_=>({..._,placement:o.get(_.parcel.id)})).sort(Ju),w=t.returns.filter(_=>!_.archived&&_.day===r&&xl(_.owners,e)).sort((_,b)=>Xe(ve(_).toLowerCase(),ve(b).toLowerCase())||Xe(_.id,b.id));return{boxes:y,returns:w,next:ep(u,r,n)}}function Ai(t){return t.boxes.length===0&&t.returns.length===0&&t.next===null}function Rl(t,e){return t===ie(e,1)}var tp="card-visibility-changed",Ci=class extends Ze{static properties={_config:{state:!0},preview:{type:Boolean},editMode:{type:Boolean}};static styles=[N,ht,hr,R`
      .list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .content:focus {
        outline: none;
      }
      .next {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px;
        margin: 10px 0 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .list + .next,
      .empty + .next {
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .next-label {
        font-weight: 500;
        color: var(--primary-text-color, #212121);
      }
      .next-title {
        font-size: inherit;
      }
      .note {
        margin: 8px 0 0;
        font-size: 0.8125rem;
        font-style: italic;
        color: var(--secondary-text-color, #727272);
      }
      :host([appearance="plain"]) .list + .next,
      :host([appearance="plain"]) .empty + .next {
        padding-top: 0;
        border-top: none;
      }
      :host([appearance="plain"]) .next .link-btn {
        padding: 0;
        color: var(--primary-text-color, #212121);
        text-align: start;
        text-decoration: none;
      }
      :host([appearance="plain"]) .next .link-btn:hover,
      :host([appearance="plain"]) .next .link-btn:focus-visible {
        text-decoration: underline;
      }
    `];connectedWhileHidden=!0;_viewCache=null;constructor(){super(),this._config=Ri({}),this.preview=!1,this.editMode=!1}static getStubConfig(){return{}}setConfig(e){this._config=Ri(e),this.setAppearance(this._config.appearance)}getCardSize(){if(this._shouldHide())return 0;let e=this._view();return e?1+Math.max(1,e.boxes.length+e.returns.length)+(e.next?1:0):2}getGridOptions(){return{columns:12,rows:"auto",min_columns:3}}_view(){let e=this.snapshot;if(!e)return null;let r=this._config.person,n=this._viewCache;if(n?.snapshot===e&&n.person===r)return n.view;let s=Tl(e,r);return this._viewCache={snapshot:e,person:r,view:s},s}_settingUp(){if(this.preview||this.editMode)return!0;let e=this.parentNode;return(e?.host??e)?.localName!=="hui-card"}_shouldHide(){if(!this._config.hide_when_empty||this._settingUp())return!1;let e=this._view();return e?Ai(e):this._snapshots.error===null}connectedCallback(){super.connectedCallback(),this.requestUpdate()}updated(e){super.updated(e),this._syncHidden()}_syncHidden(){let e=this._shouldHide();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent(tp,{bubbles:!0,composed:!0,detail:{value:!e}})))}render(){if(this._shouldHide())return c;let e=this._view(),r=Je(this._config.title,i.defaultTodayTitle);return l`<ha-card>
        ${r?l`<div class="header">
                <h2 class="title" tabindex="-1">${r}</h2>
              </div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderView(e):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderView(e){let n=this.snapshot.settings.today,s=this.locale,a=e.boxes.length===0&&e.returns.length===0,o=this._settingUp(),d=Ge(e.boxes);return l`${a?l`<p class="empty">${i.todayNothing}</p>`:l`<ul class="list">
            ${H(e.boxes,u=>u.parcel.id,({parcel:u,members:h,placement:f,riders:m})=>l`<li>
                  ${kt(u,{locale:s,placement:f,showStatus:!0,statusIcon:this._config.appearance==="plain",members:h,riders:m,possibly:this.possiblyFor(h),tag:d.get(u.id)??null,busy:h.some(g=>this._busyParcels.has(g.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
                </li>`)}
            ${H(e.returns,u=>u.id,u=>l`<li>${Ir(u,{locale:s,today:n,onOpen:this.openReturn})}</li>`)}
          </ul>`}
    ${e.next?this._renderNext(e.next,n):c}
    ${o&&this._config.hide_when_empty&&Ai(e)?l`<p class="note">${i.todayHiddenNote}</p>`:c}`}_renderNext(e,r){let n=this.locale,s=e.from?M(e.from,e.day,n):Rl(e.day,r)?i.tomorrow:$(e.day,n),a=K(e.windowStart,e.windowEnd,n);a&&(s=`${s} ${a}`),e.attempt&&(s=`${s} \xB7 ${i.nextAttempt}`);let o=x(e.parcel),d=e.parcel;return l`<p class="next">
      <span class="next-label">${i.todayNext}</span>
      ${d.restricted?l`<span class="next-title">${o}</span>`:l`<button
              type="button"
              class="link-btn next-title"
              aria-haspopup="dialog"
              data-next=${d.id}
              @click=${u=>this.openDetails(d,u.currentTarget)}
            >
              ${o}
            </button>`}
      <span class="next-when">· ${s}</span>
      ${e.more?l`<span class="next-more">${p(i.todayNextMore,{count:e.more})}</span>`:c}
    </p>`}};O("parcels-today-card",Ci);Ue("parcels-today-card",i.todayCardName,i.todayCardDescription);var Ne="unread-emails";function Vt(t){return`ignored-sender:${t}`}function nn(t){return t.sender_org||t.sender_domain||t.sender}function rp(t){let e=t.suggestion;return e?t.fill?!0:e.carrier&&!Object.hasOwn(Ce,e.carrier)?!1:e.kind==="customer_return"||e.tracking_numbers.length>0||e.order_numbers.length>0||!!e.amazon_shipment_id||!!e.reference:!1}var St=["review","filtered"],np=new Set(["not_parcel","unknown"]),Pl="payment_request",ip="order_news",sp={weekday:"short",day:"numeric",month:"short"};function El(t){return z(t.received??t.created)??-1/0}function Al(t){return[...t].sort((e,r)=>El(r)-El(e)||(e.id<r.id?-1:e.id>r.id?1:0))}function ap(t,e){if(t.day)return t.day;let r=t.parcel;return r.status==="delivered"?r.delivered_undated?null:P(r.delivered_at,e):re(r)?D(r)?.start??null:null}function op(t,e){let r=new Map(t.map(s=>[s.id,ap(s,e)??""])),n=s=>r.get(s.id)??"";return[...t].sort((s,a)=>n(a).localeCompare(n(s))||(s.id<a.id?-1:s.id>a.id?1:0))}function Mi(t,e){if(!t.has(e))return t;let r=new Map(t);return r.delete(e),r}function lp(t,e){let r=typeof t=="object"&&t!==null?t.parcel_id:void 0;return typeof r=="string"?[r]:e}function dp(t){let e=Bt(t);return e?l`<span class="meta block items-line orders"
    ><span class="items-name">${e[0]}</span><span class="items-more">${e[1]}</span></span
  >`:l`<span class="meta block items-line">${t}</span>`}var Li=class extends Gt{static properties={_config:{state:!0},_tab:{state:!0},_editing:{state:!0},_editForm:{state:!0},_editProblem:{state:!0},_busyItems:{state:!0},_itemErrors:{state:!0},_hidden:{state:!0},_confirmClearAll:{state:!0},_confirmTrust:{state:!0},_confirmIgnore:{state:!0},_status:{state:!0},_handingOff:{state:!0},_staying:{state:!0}};static styles=[N,R`
      .owner-tools {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        padding: 0 16px 16px;
      }
      .owner-tools .hint {
        flex-basis: 100%;
        margin: 0;
      }
      .tabs {
        display: flex;
        gap: 4px;
        padding: 0 12px;
        border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .tab {
        min-height: 44px;
        padding: 0 12px;
        border: none;
        border-bottom: 2px solid transparent;
        background: none;
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
        font-weight: 500;
        cursor: pointer;
      }
      .tab:hover {
        color: var(--primary-text-color, #212121);
      }
      .tab[aria-selected="true"] {
        border-bottom-color: var(--primary-color, #03a9f4);
        color: var(--primary-color, #03a9f4);
      }
      .panel {
        padding: 12px 16px 16px;
      }
      .panel:focus-visible {
        outline-offset: -2px;
      }
      .items {
        display: flex;
        flex-direction: column;
        gap: 12px;
      }
      .item {
        padding: 12px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 12px;
      }
      .item:focus-visible {
        outline-offset: 0;
      }
      .item-head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
        overflow-wrap: anywhere;
      }
      .sender {
        font-weight: 500;
        color: var(--primary-text-color, #212121);
      }
      .subject {
        margin: 4px 0 0;
        font-size: 1rem;
        font-weight: 500;
        line-height: 1.35;
        overflow-wrap: anywhere;
      }
      .meta {
        margin: 4px 0 0;
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
        overflow-wrap: anywhere;
      }
      .block {
        display: block;
      }
      .section-label {
        margin: 12px 0 4px;
        font-size: 0.8125rem;
        font-weight: 600;
        color: var(--secondary-text-color, #727272);
      }
      .facts {
        display: grid;
        grid-template-columns: minmax(6rem, max-content) minmax(0, 1fr);
        gap: 4px 12px;
        margin: 0;
        font-size: 0.875rem;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .edit-form {
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-top: 12px;
      }
      .edit-form .alert {
        margin: 0;
      }
      .filtered-hint,
      .queue-hint {
        margin-bottom: 12px;
      }
      .clear-all {
        margin: 0 0 12px;
      }
      .confirm {
        margin-bottom: 12px;
        padding: 12px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 12px;
      }
      .confirm p {
        margin: 0;
      }
      .item .confirm {
        margin: 12px 0 0;
      }
      .action-status .alert {
        margin: 0 0 12px;
      }
      .checks {
        margin-top: 8px;
        font-size: 0.875rem;
      }
      .checks summary {
        padding: 12px 0;
        cursor: pointer;
        color: var(--secondary-text-color, #727272);
      }
      .checks .codes {
        margin: 0;
        padding-inline-start: 20px;
      }
      .candidates {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .candidate {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px;
        border-radius: 8px;
        background: var(--secondary-background-color, rgba(0, 0, 0, 0.04));
        overflow-wrap: anywhere;
      }
      .candidate .grow {
        flex: 1;
        min-width: 0;
      }
      .ignored {
        margin-top: 16px;
      }
      .ignored .hint {
        margin: 0;
      }
      .subject-lines {
        margin: 4px 0 8px;
        font-size: 0.875rem;
      }
      .items-line {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      /* A box's orders: the names take the ellipsis, the "+N" stays (#51). */
      .items-line.orders {
        display: flex;
        gap: 0.25em;
        min-width: 0;
      }
      .items-name {
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .items-more {
        flex: none;
      }
    `];connectedWhileHidden=!0;_focusedItem=null;_listCache=null;_visibleCache=null;_clearingAll=!1;_decision=null;_handOffPending=!1;_boxFollowUp=null;constructor(){super(),this._config=Ti({}),this._tab="review",this._editing=null,this._editForm=vn(null),this._editProblem=null,this._busyItems=new Set,this._itemErrors=new Map,this._hidden=new Map,this._confirmClearAll=!1,this._confirmTrust=null,this._confirmIgnore=null,this._status=null,this._handingOff=!1,this._staying=!1}static getStubConfig(){return{}}setConfig(e){this._config=Ti(e)}getCardSize(){if(!this._visible())return 0;let e=this._visibleLists();if(!e)return 3;let r=this._shownTab(),n=r==="review"?e.review.length+e.suggestions.length+(this._unreadEmails()?1:0):e.filtered.length,s=r==="filtered"?this._ignoredSenders().length:0;return 2+2*Math.max(1,n)+(s?2+s:0)}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}hassChanged(){this._syncVisibility()}connectedCallback(){super.connectedCallback(),window.addEventListener(Gr,this._onShowReview)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(Gr,this._onShowReview)}_onShowReview=e=>{e.defaultPrevented||!this._visible()||(e.preventDefault(),this._tab="review",this.scrollIntoView?.({block:"start"}),this.updateComplete.then(()=>this.renderRoot.querySelector("#tab-review, #panel-review")?.focus({preventScroll:!0})))};_admin(){let e=this.snapshot;return e?e.settings.user_is_admin:this.hass?.user?.is_admin===!0}_hasContent(){let e=this.snapshot;return this._admin()||e!==null&&(e.merge_suggestions.length>0||this._actionError!==null||this._status!==null)}_visible(){return this._handingOff||this._staying||this._hasContent()}_shownTab(){return this._admin()?this._tab:"review"}_syncVisibility(){let e=!this._visible();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent("card-visibility-changed",{bubbles:!0,composed:!0,detail:{value:!e}})))}_lists(){let e=this.snapshot;return e?(this._listCache?.snapshot!==e&&(this._listCache={snapshot:e,review:Al(e.review),suggestions:op(e.merge_suggestions,e.settings?.time_zone||Intl.DateTimeFormat().resolvedOptions().timeZone),filtered:Al(e.filtered)}),this._listCache):null}_visibleLists(){let e=this._lists();if(!e)return null;let r=this._hidden;if(this._visibleCache?.lists!==e||this._visibleCache.hidden!==r){let n=this.snapshot;this._visibleCache={lists:e,hidden:r,visible:{review:Kr(e.review,r,n),suggestions:Kr(e.suggestions,r,n),filtered:Kr(e.filtered,r,n)}}}return this._visibleCache.visible}_unreadEmails(){let e=this.snapshot;return e&&e.unread_emails.count>0&&!qr(this._hidden,Ne,e)?e.unread_emails:null}_ignoredSenders(){let e=this.snapshot;if(!e?.ignored_senders.length)return[];let r=this._hidden;return r.size?e.ignored_senders.filter(n=>!qr(r,Vt(n.domain),e)):e.ignored_senders}_listed(e){if(e===Ne)return(this.snapshot?.unread_emails.count??0)>0;if(this.snapshot?.ignored_senders.some(n=>Vt(n.domain)===e))return!0;let r=this._lists();return r?[...r.review,...r.suggestions,...r.filtered].some(n=>n.id===e):!1}willUpdate(e){super.willUpdate(e);let r=this.shadowRoot?.activeElement,n=r instanceof HTMLElement?r.closest("[data-item-id]"):null;if(n){let a=[...this.renderRoot.querySelectorAll("[data-item-id]")].filter(o=>!o.closest("[hidden]"));this._focusedItem={id:n.dataset.itemId??"",index:a.indexOf(n)}}else this._focusedItem=null;this._hidden=tl(this._hidden,this.snapshot),this._confirmClearAll&&!this._visibleLists()?.filtered.length&&(this._confirmClearAll=!1,r instanceof HTMLElement&&r.closest(".confirm")&&this._focusAfterUpdate("#panel-filtered"));let s=this._lists();if(s){let a=new Set([...s.review,...s.suggestions,...s.filtered].map(o=>o.id));this._listed(Ne)&&a.add(Ne);for(let o of this.snapshot?.ignored_senders??[])a.add(Vt(o.domain));this._editing!==null&&!a.has(this._editing)&&(this._editing=null,this._editProblem=null);for(let o of this._itemErrors.keys())a.has(o)||(this._itemErrors=Mi(this._itemErrors,o))}this._staying&&this.snapshot?.merge_suggestions.length&&(this._staying=!1),this._settleDecision(),this._startsHandOff()&&(this._handingOff=!0,this._handOffPending=!0)}updated(e){super.updated(e),this._syncVisibility(),this._handOffPending&&(this._handOffPending=!1,this._handOff());let r=this._focusedItem;this._focusedItem=null;let n=this._boxFollowUp;if(n&&!this._listed(n.suggestionId)&&(this._boxFollowUp=null),!r||this.shadowRoot?.activeElement||!ct())return;let s=this._shownTab(),o=[...this.renderRoot.querySelector(`#panel-${s}`)?.querySelectorAll("[data-item-id]")??[]];(rl(o,r,n?.boxId??null)??this.renderRoot.querySelector(`#tab-${s}, #panel-${s}`))?.focus()}render(){if(!this._visible())return c;let e=this._visibleLists(),r=Je(this._config.title,i.defaultReviewTitle);return l`<ha-card>
      ${r?l`<div class="header"><h2 class="title">${r}</h2></div>`:c}
      ${this.renderBanners()}
      ${e?this._renderLists(e):l`<div class="content">${this.renderLoading()}</div>`}
      ${this._admin()?this._renderOwnerTools():c}
    </ha-card>${this.renderTestEmailDialog()}`}_renderOwnerTools(){return l`<div class="owner-tools">
      <button
        type="button"
        class="btn"
        data-test-file
        aria-describedby="test-file-hint"
        aria-haspopup="dialog"
        @click=${this._pickFile}
      >
        <ha-icon icon="mdi:email-search-outline" aria-hidden="true"></ha-icon>${i.testFile}
      </button>
      <input
        type="file"
        accept=".eml,message/rfc822"
        hidden
        data-eml-file
        @change=${this._onEmlFile}
      />
      <p class="hint" id="test-file-hint">${i.testFileHint}</p>
    </div>`}_pickFile(){this.renderRoot.querySelector("input[data-eml-file]")?.click()}_onEmlFile(e){let r=e.currentTarget,n=r.files?.[0];if(r.value="",!n)return;let s=this.renderRoot.querySelector("[data-test-file]");this.testEmailDialog()?.openFile(n,this.returnFocusTo(s))}_testEmail(e,r){let n=r.currentTarget;this.testEmailDialog()?.open(e,this.returnFocusTo(n))}_renderTestButton(e){return this._admin()?l`<button
      type="button"
      class="btn"
      data-test-email
      aria-haspopup="dialog"
      @click=${r=>this._testEmail(e,r)}
    >
      ${i.testEmail}
    </button>`:c}_renderLists(e){let r=this._renderReviewList(e.review,e.suggestions);return this._admin()?l`${this._renderTabs(e.review.length+e.suggestions.length+(this._unreadEmails()?1:0),e.filtered.length)}
      <div
        class="panel"
        role="tabpanel"
        id="panel-review"
        aria-labelledby="tab-review"
        tabindex="0"
        ?hidden=${this._tab!=="review"}
      >
        ${r}
      </div>
      <div
        class="panel"
        role="tabpanel"
        id="panel-filtered"
        aria-labelledby="tab-filtered"
        tabindex="0"
        ?hidden=${this._tab!=="filtered"}
      >
        ${this._renderFilteredList(e.filtered)}
      </div>`:l`<div
        class="panel"
        role="region"
        id="panel-review"
        aria-label=${i.tabReview}
        tabindex="0"
      >
        ${r}
      </div>`}_renderTabs(e,r){let n=s=>p(i.tabCount,{label:s==="review"?i.tabReview:i.tabFiltered,count:s==="review"?e:r});return l`<div
      class="tabs"
      role="tablist"
      aria-label=${i.reviewTabs}
      @keydown=${this._onTabKeyDown}
    >
      ${St.map(s=>{let a=this._tab===s;return l`<button
          type="button"
          class="tab"
          role="tab"
          id="tab-${s}"
          data-tab=${s}
          aria-selected=${a?"true":"false"}
          aria-controls="panel-${s}"
          tabindex=${a?"0":"-1"}
          @click=${this._onTabClick}
        >
          ${n(s)}
        </button>`})}
    </div>`}_renderReviewList(e,r){let n=this.snapshot?.settings,s=n?nl(n.ai_queue,n.ai_queue_seconds):null,a=s?l`<p class="hint queue-hint">${s}</p>`:c,o=this._renderStatus("review"),d=this._unreadEmails();return!e.length&&!r.length&&!d?l`${o}${a}<p class="empty">${i.emptyReview}</p>`:l`${o}${a}<div class="items">
      ${d?this._renderUnreadEmails(d):c}
      ${H(r,u=>u.id,(u,h)=>this._renderMergeSuggestion(u,h))}
      ${H(e,u=>u.id,(u,h)=>this._renderReviewItem(u,h))}
    </div>`}_renderUnreadEmails(e){let r=this._busyItems.has(Ne)?"true":"false",n=e.newest?I(e.newest,this.locale):"";return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${Ne}
      aria-labelledby="unread-emails-title"
      aria-busy=${r}
    >
      <h3 class="subject" id="unread-emails-title">${sl(e)}</h3>
      ${n?l`<p class="meta">
            ${p(e.count===1?i.receivedOn:i.unreadNewest,{date:n})}
          </p>`:c}
      <p class="hint">${i.unreadHint}</p>
      ${this._renderError(Ne)}
      <div class="row-actions">
        <button
          type="button"
          class="btn primary"
          title=${i.unreadRetryHint}
          aria-disabled=${r}
          @click=${this._retryUnread}
        >
          ${i.retry}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.unreadDismissHint}
          aria-disabled=${r}
          @click=${this._dismissUnread}
        >
          ${i.dismiss}
        </button>
      </div>
    </article>`}_renderMergeSuggestion(e,r){let n=this.locale,a=this._busyItems.has(e.id)?"true":"false",o=`suggestion-subject-${r}`,d=Wt(e.parcel,n),u=Mr(e.reason)?we(e.parcel):null,h=ta(e.reason,e.parcel),f=e.reason==="box_more",m=this.snapshot?.settings,g=m?[...e.candidates].sort(Nn(e.parcel,{today:m.today,timeZone:m.time_zone})):e.candidates;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      data-box-more=${f?e.parcel.id:c}
      aria-labelledby=${o}
      aria-busy=${a}
    >
      <div class="item-head">
        <span class="badge warning">${i.possibleDuplicate}</span>
      </div>
      <h3 class="subject" id=${o}>
        ${f?i.boxMoreTitle:p(i.suggestionTitle,{parcel:u??wt(e.parcel,n).title})}
      </h3>
      <p class="subject-lines">${this._renderLines(e.parcel)}</p>
      ${h?l`<p class="meta">${p(i.reasonIs,{reason:h})}</p>`:c}
      <p class="hint">${f?i.boxMoreHint:i.suggestionHint}</p>
      <ul class="candidates">
        ${g.map(y=>{let w=Wt(y,n);return l`<li class="candidate">
            <span class="grow"
              >${this._renderLines(y)}${Ht(e.parcel,y)?l`<span class="meta block" data-makes-private>${i.mergeMakesPrivate}</span>`:c}</span
            >
            <button
              type="button"
              class="btn"
              aria-label=${u?p(i.mergeIntoBoxLabel,{order:Vn(y),box:u}):p(i.mergeSuggestedLabel,{candidate:w,title:d})}
              aria-disabled=${a}
              @click=${()=>this._decide(e,"suggestion/accept",{suggestion_id:e.id,parcel_id:y.id},_=>({parcels:lp(_,[y.id,e.parcel.id]),message:i.reviewDoneMerged}),va(e)&&g.length>1)}
            >
              ${i.mergeSuggested}
            </button>
          </li>`})}
      </ul>
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-label=${p(f?i.boxDoneLabel:i.keepApartLabel,{title:u??d})}
          aria-disabled=${a}
          @click=${()=>this._decide(e,"suggestion/dismiss",{suggestion_id:e.id},()=>({parcels:[e.parcel.id],message:i.reviewDoneKeptApart}))}
        >
          ${f?i.done:i.keepApart}
        </button>
      </div>
    </article>`}_renderLines(e){let r=wt(e,this.locale),n=zt(e,this.locale);return l`<span class="block"><strong>${r.title}</strong> · ${r.when}</span>
      <span class="meta block">${r.carrier}</span>
      ${n?l`<span class="meta block">${n}</span>`:c}
      ${r.emails?l`<span class="meta block">${r.emails}</span>`:c}
      ${dp(r.items??r.noItems)}`}_renderStatus(e){let r=this._status?.tab===e?this._status:null;return l`<div class="action-status" role="status">
      ${r?l`<div class="alert">
            <ha-icon icon=${r.icon} aria-hidden="true"></ha-icon>
            <span class="grow">${r.text}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}_renderFilteredList(e){return l`${this._renderStatus("filtered")}
      <p class="hint filtered-hint">${i.filteredHint}</p>
      ${e.length?l`${this._renderClearAll()}
            <div class="items">
            ${H(e,r=>r.id,(r,n)=>this._renderFilteredItem(r,n))}
          </div>`:l`<p class="empty">${i.emptyFiltered}</p>`}
      ${this._renderIgnoredSenders()}`}_renderIgnoredSenders(){let e=this._ignoredSenders();return e.length?l`<section class="ignored" aria-labelledby="ignored-senders-title">
      <h3 class="section-label" id="ignored-senders-title">${i.ignoredSenders}</h3>
      <p class="hint">${i.ignoredSendersHint}</p>
      <ul class="candidates">
        ${H(e,r=>r.domain,r=>{let n=Vt(r.domain),s=this._busyItems.has(n)?"true":"false";return l`<li
              class="ignored-sender"
              tabindex="-1"
              data-item-id=${n}
              aria-busy=${s}
            >
              <div class="candidate">
                <span class="grow">${r.domain}</span>
                <button
                  type="button"
                  class="btn"
                  aria-label=${p(i.stopIgnoringLabel,{domain:r.domain})}
                  aria-disabled=${s}
                  @click=${()=>{this._unignore(r.domain)}}
                >
                  ${i.stopIgnoring}
                </button>
              </div>
              ${this._renderError(n)}
            </li>`})}
      </ul>
    </section>`:c}_renderClearAll(){return this._confirmClearAll?l`<div
      class="confirm"
      role="group"
      aria-labelledby="clear-all-question"
      @keydown=${this._onConfirmKeyDown}
    >
      <p id="clear-all-question">${i.clearAllQuestion}</p>
      <div class="row-actions">
        <button type="button" class="btn danger primary" @click=${this._clearAll}>
          ${i.clearAll}
        </button>
        <button type="button" class="btn" id="clear-all-cancel" @click=${this._cancelClearAll}>
          ${i.cancel}
        </button>
      </div>
    </div>`:l`<div class="row-actions clear-all">
        <button type="button" class="btn" id="clear-all" @click=${this._askClearAll}>
          ${i.clearAll}
        </button>
      </div>`}_renderHead(e,r,n=c){let s=ll({subject:e.subject,removed:e.removed===!0});return l`<div class="item-head">
        <span class="sender">${e.sender||e.sender_domain}</span>${n}
      </div>
      <h3 class="subject" id=${r}>${s}</h3>`}_renderError(e){let r=this._itemErrors.get(e);return r?l`<div class="alert error" role="alert">
          <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${r}</span>
        </div>`:c}_renderReviewItem(e,r){let n=this.locale,s=this._busyItems.has(e.id),a=this._editing===e.id,o=`review-subject-${r}`,d=e.received??e.created,u=Ft(e.reason),h=[d?p(i.receivedOn,{date:I(d,n)}):"",e.mailbox_owner?p(i.mailboxOf,{owner:e.mailbox_owner}):"",u?p(i.reasonIs,{reason:u}):""].filter(Boolean),f=e.source==="ai"?l`<span class="badge ai" title=${i.aiSuggestionLabel}>
            ${i.aiBadge}<span class="sr-only">, ${i.aiSuggestionLabel}</span>
          </span>`:c;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${o}
      aria-busy=${s?"true":"false"}
    >
      ${this._renderHead(e,o,f)}
      ${h.length?l`<p class="meta">${h.join(" \xB7 ")}</p>`:c}
      ${e.authenticated?c:l`<div class="alert warning">
            <ha-icon icon="mdi:shield-alert-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              <strong class="block">${i.unverifiedSender}</strong>
              ${e.trusted_sender?p(i.trustedSenderNote,{domain:nn(e)}):i.unverifiedSenderHint}
            </span>
          </div>`}
      ${e.reason===Pl?this._renderPaymentRequest(e):c}
      ${e.reason===ip?l`<p class="hint" data-order-news>${i.orderNewsHint}</p>`:c}
      ${e.checks?this._renderChecks(e.checks):c}
      ${e.errors.length?this._renderFailedChecks(e.errors):c}
      ${e.notes.length?this._renderNotes(e.notes):c}
      ${a?this._renderEditForm(e,s):this._renderSuggestion(e.suggestion)}
      ${this._renderError(e.id)} ${a?c:this._renderReviewActions(e,s)}
    </article>`}_renderPaymentRequest(e){let r=e.suggestion?T({carrier:e.suggestion.carrier,carrier_name:null}):null;return l`<div class="alert warning" data-payment-request>
      <ha-icon icon="mdi:shield-alert-outline" aria-hidden="true"></ha-icon>
      <span class="grow">
        <strong class="block">${i.paymentRequest}</strong>
        ${r?p(i.paymentRequestHint,{carrier:r}):i.paymentRequestHintAny}
      </span>
    </div>`}_renderChecks(e){return l`<details class="checks">
      <summary>${i.senderChecks}</summary>
      <dl class="facts">
        ${ol(e).map(([r,n])=>l`<dt>${r}</dt><dd>${n}</dd>`)}
      </dl>
    </details>`}_renderFailedChecks(e){return l`<details class="checks">
      <summary>${i.failedChecks}</summary>
      <ul class="codes">
        ${e.map(r=>{let n=wr(r);return l`<li><code>${r}</code>${n?`: ${n}`:c}</li>`})}
      </ul>
    </details>`}_renderNotes(e){return l`<details class="checks">
      <summary>${i.aiNotes}</summary>
      <p class="hint">${i.aiNotesHint}</p>
      <ul class="codes">
        ${e.map(r=>{let n=vr(r);return l`<li><code>${r}</code>${n?`: ${n}`:c}</li>`})}
      </ul>
    </details>`}_renderSuggestion(e){if(!e)return l`<p class="hint section-label">${i.noSuggestion}</p>`;let r=this.locale,n=D(e),s=[[i.fieldKind,ze(e.kind)||null],[i.fieldMerchant,e.merchant],[i.fieldCarrier,T({carrier:e.carrier,carrier_name:null})],[i.fieldTrackingNumbers,e.tracking_numbers.join(", ")||null],[i.fieldOrderNumbers,e.order_numbers.join(", ")||null],[i.fieldReference,e.reference],[e.kind==="customer_return"?i.pickup:i.expected,n?M(n.start,n.end,r,sp):null],[i.timeWindow,K(e.window_start,e.window_end,r)],[i.pickupPoint,e.pickup_point],[i.pickupCode,e.pickup_code],[i.items,e.items.length?l`<ul>
              ${e.items.map(a=>l`<li>${a}</li>`)}
            </ul>`:null]];return l`<p class="section-label">${i.suggestion}</p>
      <dl class="facts">
        ${s.filter(([,a])=>a!==null&&a!=="").map(([a,o])=>l`<dt>${a}</dt><dd>${o}</dd>`)}
      </dl>`}_renderReviewActions(e,r){let n=r?"true":"false",s=nn(e),a=rp(e),o=e.reason===Pl,d=e.known_sender?i.dismissKnownHint:e.free_mail?i.dismissFreeMailHint:null,u=`dismiss-hint-${e.id}`;return l`<div class="row-actions">
      ${a?l`<button
            type="button"
            class=${o?"btn":"btn primary"}
            aria-disabled=${n}
            @click=${()=>this._accept(e)}
          >
            ${i.accept}
          </button>`:c}
      <button
        type="button"
        class=${a||o?"btn":"btn primary"}
        data-edit
        aria-disabled=${n}
        @click=${()=>this._startEdit(e)}
      >
        ${i.edit}
      </button>
      <button
        type="button"
        class=${o?"btn primary":"btn"}
        aria-describedby=${d?u:c}
        aria-disabled=${n}
        @click=${()=>this._command(e.id,"review/dismiss",{review_id:e.id})}
      >
        ${i.dismiss}
      </button>
      ${e.trusted_sender||e.fill||d?c:l`<button
            type="button"
            class="btn"
            data-trust
            title=${p(i.trustSenderHint,{domain:s})}
            aria-disabled=${n}
            aria-expanded=${e.authenticated?c:this._confirmTrust===e.id?"true":"false"}
            @click=${()=>this._askTrust(e)}
          >
            ${i.trustSender}
          </button>`}
      ${d?c:l`<button
            type="button"
            class="btn danger"
            data-ignore
            title=${p(i.ignoreSenderHint,{domain:s})}
            aria-disabled=${n}
            aria-expanded=${this._confirmIgnore===e.id?"true":"false"}
            @click=${()=>this._askIgnore(e)}
          >
            ${i.ignoreSender}
          </button>`}
      ${this._renderTestButton({review_id:e.id})}
    </div>
    ${d?l`<p class="hint" id=${u}>${p(d,{domain:s})}</p>`:c}
    ${this._confirmTrust===e.id?this._renderTrustConfirm(e,s,r):c}
    ${this._confirmIgnore===e.id?this._renderIgnoreConfirm(e,s,r):c}`}_renderIgnoreConfirm(e,r,n){let s=`ignore-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${a=>this._onIgnoreKeyDown(a,e.id)}
    >
      <p id=${s}>${p(i.ignoreQuestion,{domain:r})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${n?"true":"false"}
          @click=${()=>this._ignore(e)}
        >
          ${p(i.ignoreConfirm,{domain:r})}
        </button>
        <button
          type="button"
          class="btn"
          data-ignore-cancel
          @click=${()=>this._cancelIgnore(e.id)}
        >
          ${i.cancel}
        </button>
      </div>
    </div>`}_renderTrustConfirm(e,r,n){let s=`trust-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${a=>this._onTrustKeyDown(a,e.id)}
    >
      <p id=${s}>${p(i.trustQuestion,{domain:r})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${n?"true":"false"}
          @click=${()=>{this._trust(e)}}
        >
          ${p(i.trustConfirm,{domain:r})}
        </button>
        <button type="button" class="btn" data-trust-cancel @click=${()=>this._cancelTrust(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </div>`}_renderEditForm(e,r){let n=this._editForm,s=this._editProblem,a=Object.keys(lr).filter(h=>!np.has(h)||h===n.kind);a.includes(n.kind)||a.unshift(n.kind);let o=or();n.carrier&&!Object.hasOwn(Ce,n.carrier)&&o.unshift({id:n.carrier,name:n.carrier});let d=(h,f,m="text")=>{let g=s?.field===h;return l`<label class="field">
        <span class="field-label">${f}</span>
        <input
          type=${m}
          name=${h}
          autocomplete="off"
          .value=${j(n[h])}
          aria-invalid=${g?"true":"false"}
          aria-describedby=${g?"edit-error":c}
          @input=${this._onEditInput}
        />
      </label>`},u=(h,f,m)=>l`<label class="field">
      <span class="field-label">${f}</span>
      <textarea
        name=${h}
        rows="2"
        autocomplete="off"
        spellcheck="false"
        .value=${j(n[h])}
        aria-describedby=${m}
        @input=${this._onEditInput}
      ></textarea>
    </label>`;return l`<form id="edit-form" class="edit-form" novalidate @submit=${this._submitEdit}>
      <div class="form-grid">
        <label class="field">
          <span class="field-label">${i.fieldKind}</span>
          <select name="kind" data-first @change=${this._onEditInput}>
            ${a.map(h=>l`<option value=${h} ?selected=${h===n.kind}>
                  ${ze(h)||h}
                </option>`)}
          </select>
        </label>
        ${d("merchant",i.fieldMerchant)}
        <label class="field">
          <span class="field-label">${i.fieldCarrier}</span>
          <select name="carrier" @change=${this._onEditInput}>
            <option value="" ?selected=${n.carrier===""}>${i.carrierUnknown}</option>
            ${o.map(h=>l`<option value=${h.id} ?selected=${h.id===n.carrier}>
                  ${h.name}
                </option>`)}
          </select>
        </label>
        <div class="field">
          ${u("tracking_numbers",i.fieldTrackingNumbers,"edit-hint-tracking")}
          <p class="hint" id="edit-hint-tracking">${i.hintList}</p>
        </div>
        <div class="field">
          ${u("order_numbers",i.fieldOrderNumbers,"edit-hint-orders")}
          <p class="hint" id="edit-hint-orders">${i.hintList}</p>
        </div>
        ${d("reference",i.fieldReference)}
        ${d("eta_start",i.fieldEtaStart,"date")}
        ${d("eta_end",i.fieldEtaEnd,"date")}
        ${d("window_start",i.fieldWindowStart,"time")}
        ${d("window_end",i.fieldWindowEnd,"time")}
        ${d("pickup_point",i.fieldPickupPoint)}
        ${d("pickup_code",i.fieldPickupCode)}
        <label class="field wide">
          <span class="field-label">${i.fieldItems}</span>
          <textarea
            name="items"
            rows="3"
            .value=${j(n.items)}
            aria-describedby="edit-hint-items"
            @input=${this._onEditInput}
          ></textarea>
          <span class="hint" id="edit-hint-items">${i.hintItems}</span>
        </label>
      </div>
      ${s?l`<div class="alert error" id="edit-error" role="alert">
            <span class="grow">${s.message}</span>
          </div>`:c}
      <div class="row-actions">
        <button type="submit" class="btn primary" aria-disabled=${r?"true":"false"}>
          ${i.acceptWithChanges}
        </button>
        <button type="button" class="btn" @click=${()=>this._cancelEdit(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </form>`}_renderFilteredItem(e,r){let n=`filtered-subject-${r}`,s=e.received??e.created,a=this._busyItems.has(e.id);return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${n}
      aria-busy=${a?"true":"false"}
    >
      ${this._renderHead(e,n)}
      ${s?l`<p class="meta">
            ${p(i.receivedOn,{date:I(s,this.locale)})}
          </p>`:c}
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-disabled=${a?"true":"false"}
          @click=${()=>this._command(e.id,"review/restore",{filtered_id:e.id})}
        >
          ${i.restore}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.clearHint}
          aria-disabled=${a?"true":"false"}
          @click=${()=>this._command(e.id,"filtered/clear",{filtered_id:e.id})}
        >
          ${i.clear}
        </button>
        ${this._renderTestButton({filtered_id:e.id})}
      </div>
    </article>`}_selectTab(e,r){this._tab=e,r&&this.updateComplete.then(()=>this.renderRoot.querySelector(`#tab-${e}`)?.focus())}_onTabClick(e){let r=e.currentTarget.dataset.tab;this._selectTab(r,!1)}_onTabKeyDown(e){let r=St.indexOf(this._tab),n=getComputedStyle(e.currentTarget).direction==="rtl",s;switch(e.key){case"ArrowRight":s=r+(n?-1:1);break;case"ArrowLeft":s=r+(n?1:-1);break;case"Home":s=0;break;case"End":s=St.length-1;break;default:return}e.preventDefault();let a=St[(s+St.length)%St.length];a&&this._selectTab(a,!0)}_focusAfterUpdate(e){this.updateComplete.then(()=>this.renderRoot.querySelector(e)?.focus())}_askClearAll(){this._confirmClearAll=!0,this._focusAfterUpdate("#clear-all-cancel")}_cancelClearAll(){this._confirmClearAll=!1,this._focusAfterUpdate("#clear-all")}_onConfirmKeyDown(e){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelClearAll())}async _clearAll(){let e=this.hass,r=this._visibleLists()?.filtered.map(n=>n.id)??[];if(!(!e||this._clearingAll||!r.length)){this._clearingAll=!0,this._confirmClearAll=!1,this._hidden=bi(this._hidden,r),this._focusAfterUpdate("#panel-filtered");try{await L(e,"filtered/clear_all"),this._hidden=vi(this._hidden,r,this.snapshot,n=>this._listed(n))}catch(n){this._hidden=yi(this._hidden,r),this.showActionError(p(i.actionFailed,{message:B(n)}))}finally{this._clearingAll=!1}}}_focusedItemId(){return this.shadowRoot?.activeElement?.closest("[data-item-id]")?.dataset.itemId??null}_focusHandedOn(){let e=this.shadowRoot?.activeElement;return e?e.matches("[data-item-id]"):ct()}_focusInItem(e,r){this.updateComplete.then(()=>{let n=this.renderRoot.querySelector(`[data-item-id="${CSS.escape(e)}"]`);(n?.querySelector(r)??n)?.focus()})}_startEdit(e){this._busyItems.has(e.id)||(this._editing=e.id,this._editForm=vn(e.suggestion),this._editProblem=null,this._itemErrors=Mi(this._itemErrors,e.id),this._focusInItem(e.id,"[data-first]"))}_cancelEdit(e){this._editing=null,this._editProblem=null,this._focusInItem(e,"[data-edit]")}_onEditInput(e){let r=e.currentTarget,n=r.name;this._editForm={...this._editForm,[n]:r.value},this._editProblem=null}_submitEdit(e){e.preventDefault();let r=this._editing;if(r===null||this._busyItems.has(r))return;let n=pr(this._editForm);if(n){this._editProblem=n,this._focusInItem(r,`[name="${n.field}"]`);return}this._command(r,"review/accept",{review_id:r,overrides:Ns(this._editForm)},{onSuccess:()=>{this._editing===r&&(this._editing=null)}})}_accept(e){this._command(e.id,"review/accept",{review_id:e.id})}_askTrust(e){if(!this._busyItems.has(e.id)){if(this._confirmIgnore=null,e.authenticated){this._trust(e);return}this._confirmTrust=e.id,this._focusInItem(e.id,"[data-trust-cancel]")}}_cancelTrust(e){this._confirmTrust=null,this._focusInItem(e,"[data-trust]")}_onTrustKeyDown(e,r){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelTrust(r))}async _trust(e){let r=nn(e);this._confirmTrust=null,this._status=null,this._focusInItem(e.id,"[data-trust]"),await this._command(e.id,"review/trust_sender",{review_id:e.id},{hide:!1,onSuccess:n=>{let s=n??{};this._status={icon:"mdi:shield-check-outline",text:il({domain:s.domain??r,added:s.added??0,rechecking:s.rechecking??0,kept:s.kept??0}),tab:"review"}}})}_askIgnore(e){this._busyItems.has(e.id)||(this._confirmTrust=null,this._confirmIgnore=e.id,this._focusInItem(e.id,"[data-ignore-cancel]"))}_cancelIgnore(e){this._confirmIgnore=null,this._focusInItem(e,"[data-ignore]")}_onIgnoreKeyDown(e,r){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelIgnore(r))}_ignore(e){let r=nn(e);this._confirmIgnore=null,this._status=null,this._command(e.id,"review/ignore_sender",{review_id:e.id},{onSuccess:n=>{let s=n??{};this._status={icon:"mdi:email-off-outline",text:p(i.ignoreDone,{domain:typeof s.domain=="string"&&s.domain?s.domain:r}),tab:"review"}}})}async _unignore(e){let r=Vt(e);this._status=null,await this._command(r,"sender/unignore",{domain:e},{onSuccess:n=>{this._status={icon:"mdi:email-check-outline",text:p(i.unignoreDone,{domain:Lo(n).domain||e}),tab:"filtered"}}})}async _retryUnread(){this._status=null,await this._command(Ne,"mail/retry_failed",{},{hide:!1,onSuccess:e=>{this._status={icon:"mdi:email-sync-outline",text:al(Mo(e)),tab:"review"}}})}async _dismissUnread(){await this._command(Ne,"mail/dismiss_failed",{})}_dismissStatus(){this._status=null,this.keepFocus(()=>this.messageFocusTarget())}messageFocusTarget(){return this.renderRoot.querySelector(`#panel-${this._shownTab()}`)}_decide(e,r,n,s,a=!1){if(!this.hass||this._busyItems.has(e.id)||this._hidden.has(e.id))return;this._admin()||(this._status=null),this._boxFollowUp=a?{boxId:e.parcel.id,suggestionId:e.id}:null;let o=null,d=this._command(e.id,r,n,{hide:!a,onSuccess:u=>{o=s(u)}}).then(()=>o);this._decision={suggestionId:e.id,done:d}}_settleDecision(){let e=this._decision;e&&this._hasContent()&&!this.snapshot?.merge_suggestions.some(r=>r.id===e.suggestionId)&&(this._decision=null)}_startsHandOff(){return!this._handingOff&&!this._staying&&!this.hidden&&!this._hasContent()&&!!(this.shadowRoot?.activeElement||this._decision!==null&&ct())}async _handOff(){let e=this._decision,r=e?await e.done:null;if(this._decision===e&&(this._decision=null),await new Promise(s=>setTimeout(s,0)),!this.isConnected||this._hasContent()||!this.shadowRoot?.activeElement&&!ct()){this._handingOff=!1;return}let n=r?.message??i.reviewDoneNothing;cl({parcels:r?.parcels??[],message:n})||(r&&(this._status={icon:"mdi:check",text:r.message,tab:"review"}),this._staying=!0,this.keepFocus(()=>this.messageFocusTarget())),this._handingOff=!1}async _command(e,r,n,{hide:s=!0,onSuccess:a}={}){let o=this.hass;if(!o||this._busyItems.has(e)||this._hidden.has(e))return;let d=this._focusedItemId()===e;this._busyItems=new Set([...this._busyItems,e]),this._itemErrors=Mi(this._itemErrors,e),s&&(this._hidden=bi(this._hidden,[e]));try{let u=await L(o,r,n);s&&(this._hidden=vi(this._hidden,[e],this.snapshot,h=>this._listed(h))),a?.(u)}catch(u){this._hidden=yi(this._hidden,[e]);let h=p(i.actionFailed,{message:B(u)});this._listed(e)?(this._itemErrors=new Map([...this._itemErrors,[e,h]]),d&&s&&this._focusHandedOn()&&this._focusInItem(e,"[data-edit]")):this.showActionError(h)}finally{let u=new Set(this._busyItems);u.delete(e),this._busyItems=u}}};O("parcels-review-card",Li);Ue("parcels-review-card",i.reviewCardName,i.reviewCardDescription);
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
lit-html/directive.js:
lit-html/directives/repeat.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/directive-helpers.js:
lit-html/directives/live.js:
  (**
   * @license
   * Copyright 2020 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/directives/style-map.js:
lit-html/directives/class-map.js:
  (**
   * @license
   * Copyright 2018 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
