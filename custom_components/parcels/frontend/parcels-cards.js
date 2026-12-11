var bt=globalThis,vt=bt.ShadowRoot&&(bt.ShadyCSS===void 0||bt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,fn=Symbol(),gr=new WeakMap,it=class{constructor(e,n,r){if(this._$cssResult$=!0,r!==fn)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=n}get styleSheet(){let e=this.o,n=this.t;if(vt&&e===void 0){let r=n!==void 0&&n.length===1;r&&(e=gr.get(n)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),r&&gr.set(n,e))}return e}toString(){return this.cssText}},_r=t=>new it(typeof t=="string"?t:t+"",void 0,fn),R=(t,...e)=>{let n=t.length===1?t[0]:e.reduce((r,i,o)=>r+(a=>{if(a._$cssResult$===!0)return a.cssText;if(typeof a=="number")return a;throw Error("Value passed to 'css' function must be a 'css' function result: "+a+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+t[o+1],t[0]);return new it(n,t,fn)},br=(t,e)=>{if(vt)t.adoptedStyleSheets=e.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of e){let r=document.createElement("style"),i=bt.litNonce;i!==void 0&&r.setAttribute("nonce",i),r.textContent=n.cssText,t.appendChild(r)}},gn=vt?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let n="";for(let r of e.cssRules)n+=r.cssText;return _r(n)})(t):t;var{is:Ao,defineProperty:Eo,getOwnPropertyDescriptor:Co,getOwnPropertyNames:Po,getOwnPropertySymbols:Lo,getPrototypeOf:Oo}=Object,yt=globalThis,vr=yt.trustedTypes,Io=vr?vr.emptyScript:"",No=yt.reactiveElementPolyfillSupport,st=(t,e)=>t,_n={toAttribute(t,e){switch(e){case Boolean:t=t?Io:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let n=t;switch(e){case Boolean:n=t!==null;break;case Number:n=t===null?null:Number(t);break;case Object:case Array:try{n=JSON.parse(t)}catch{n=null}}return n}},wr=(t,e)=>!Ao(t,e),yr={attribute:!0,type:String,converter:_n,reflect:!1,useDefault:!1,hasChanged:wr};Symbol.metadata??=Symbol("metadata"),yt.litPropertyMetadata??=new WeakMap;var ue=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,n=yr){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(e,n),!n.noAccessor){let r=Symbol(),i=this.getPropertyDescriptor(e,r,n);i!==void 0&&Eo(this.prototype,e,i)}}static getPropertyDescriptor(e,n,r){let{get:i,set:o}=Co(this.prototype,e)??{get(){return this[n]},set(a){this[n]=a}};return{get:i,set(a){let d=i?.call(this);o?.call(this,a),this.requestUpdate(e,d,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??yr}static _$Ei(){if(this.hasOwnProperty(st("elementProperties")))return;let e=Oo(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(st("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(st("properties"))){let n=this.properties,r=[...Po(n),...Lo(n)];for(let i of r)this.createProperty(i,n[i])}let e=this[Symbol.metadata];if(e!==null){let n=litPropertyMetadata.get(e);if(n!==void 0)for(let[r,i]of n)this.elementProperties.set(r,i)}this._$Eh=new Map;for(let[n,r]of this.elementProperties){let i=this._$Eu(n,r);i!==void 0&&this._$Eh.set(i,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let n=[];if(Array.isArray(e)){let r=new Set(e.flat(1/0).reverse());for(let i of r)n.unshift(gn(i))}else e!==void 0&&n.push(gn(e));return n}static _$Eu(e,n){let r=n.attribute;return r===!1?void 0:typeof r=="string"?r:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,n=this.constructor.elementProperties;for(let r of n.keys())this.hasOwnProperty(r)&&(e.set(r,this[r]),delete this[r]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return br(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,n,r){this._$AK(e,r)}_$ET(e,n){let r=this.constructor.elementProperties.get(e),i=this.constructor._$Eu(e,r);if(i!==void 0&&r.reflect===!0){let o=(r.converter?.toAttribute!==void 0?r.converter:_n).toAttribute(n,r.type);this._$Em=e,o==null?this.removeAttribute(i):this.setAttribute(i,o),this._$Em=null}}_$AK(e,n){let r=this.constructor,i=r._$Eh.get(e);if(i!==void 0&&this._$Em!==i){let o=r.getPropertyOptions(i),a=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:_n;this._$Em=i;let d=a.fromAttribute(n,o.type);this[i]=d??this._$Ej?.get(i)??d,this._$Em=null}}requestUpdate(e,n,r,i=!1,o){if(e!==void 0){let a=this.constructor;if(i===!1&&(o=this[e]),r??=a.getPropertyOptions(e),!((r.hasChanged??wr)(o,n)||r.useDefault&&r.reflect&&o===this._$Ej?.get(e)&&!this.hasAttribute(a._$Eu(e,r))))return;this.C(e,n,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,n,{useDefault:r,reflect:i,wrapped:o},a){r&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,a??n??this[e]),o!==!0||a!==void 0)||(this._$AL.has(e)||(this.hasUpdated||r||(n=void 0),this._$AL.set(e,n)),i===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,o]of this._$Ep)this[i]=o;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[i,o]of r){let{wrapped:a}=o,d=this[i];a!==!0||this._$AL.has(i)||d===void 0||this.C(i,void 0,o,d)}}let e=!1,n=this._$AL;try{e=this.shouldUpdate(n),e?(this.willUpdate(n),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(n)):this._$EM()}catch(r){throw e=!1,this._$EM(),r}e&&this._$AE(n)}willUpdate(e){}_$AE(e){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(e){}firstUpdated(e){}};ue.elementStyles=[],ue.shadowRootOptions={mode:"open"},ue[st("elementProperties")]=new Map,ue[st("finalized")]=new Map,No?.({ReactiveElement:ue}),(yt.reactiveElementVersions??=[]).push("2.1.2");var vn=globalThis,kr=t=>t,wt=vn.trustedTypes,$r=wt?wt.createPolicy("lit-html",{createHTML:t=>t}):void 0,yn="$lit$",pe=`lit$${Math.random().toFixed(9).slice(2)}$`,wn="?"+pe,Mo=`<${wn}>`,Me=document,at=()=>Me.createComment(""),lt=t=>t===null||typeof t!="object"&&typeof t!="function",kn=Array.isArray,Er=t=>kn(t)||typeof t?.[Symbol.iterator]=="function",bn=`[ 	
\f\r]`,ot=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,xr=/-->/g,Sr=/>/g,Ie=RegExp(`>|${bn}(?:([^\\s"'>=/]+)(${bn}*=${bn}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Tr=/'/g,Rr=/"/g,Cr=/^(?:script|style|textarea|title)$/i,$n=t=>(e,...n)=>({_$litType$:t,strings:e,values:n}),l=$n(1),od=$n(2),ad=$n(3),O=Symbol.for("lit-noChange"),c=Symbol.for("lit-nothing"),Ar=new WeakMap,Ne=Me.createTreeWalker(Me,129);function Pr(t,e){if(!kn(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return $r!==void 0?$r.createHTML(e):e}var Lr=(t,e)=>{let n=t.length-1,r=[],i,o=e===2?"<svg>":e===3?"<math>":"",a=ot;for(let d=0;d<n;d++){let u=t[d],h,g,m=-1,f=0;for(;f<u.length&&(a.lastIndex=f,g=a.exec(u),g!==null);)f=a.lastIndex,a===ot?g[1]==="!--"?a=xr:g[1]!==void 0?a=Sr:g[2]!==void 0?(Cr.test(g[2])&&(i=RegExp("</"+g[2],"g")),a=Ie):g[3]!==void 0&&(a=Ie):a===Ie?g[0]===">"?(a=i??ot,m=-1):g[1]===void 0?m=-2:(m=a.lastIndex-g[2].length,h=g[1],a=g[3]===void 0?Ie:g[3]==='"'?Rr:Tr):a===Rr||a===Tr?a=Ie:a===xr||a===Sr?a=ot:(a=Ie,i=void 0);let _=a===Ie&&t[d+1].startsWith("/>")?" ":"";o+=a===ot?u+Mo:m>=0?(r.push(h),u.slice(0,m)+yn+u.slice(m)+pe+_):u+pe+(m===-2?d:_)}return[Pr(t,o+(t[n]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),r]},dt=class t{constructor({strings:e,_$litType$:n},r){let i;this.parts=[];let o=0,a=0,d=e.length-1,u=this.parts,[h,g]=Lr(e,n);if(this.el=t.createElement(h,r),Ne.currentNode=this.el.content,n===2||n===3){let m=this.el.content.firstChild;m.replaceWith(...m.childNodes)}for(;(i=Ne.nextNode())!==null&&u.length<d;){if(i.nodeType===1){if(i.hasAttributes())for(let m of i.getAttributeNames())if(m.endsWith(yn)){let f=g[a++],_=i.getAttribute(m).split(pe),w=/([.?@])?(.*)/.exec(f);u.push({type:1,index:o,name:w[2],strings:_,ctor:w[1]==="."?$t:w[1]==="?"?xt:w[1]==="@"?St:Fe}),i.removeAttribute(m)}else m.startsWith(pe)&&(u.push({type:6,index:o}),i.removeAttribute(m));if(Cr.test(i.tagName)){let m=i.textContent.split(pe),f=m.length-1;if(f>0){i.textContent=wt?wt.emptyScript:"";for(let _=0;_<f;_++)i.append(m[_],at()),Ne.nextNode(),u.push({type:2,index:++o});i.append(m[f],at())}}}else if(i.nodeType===8)if(i.data===wn)u.push({type:2,index:o});else{let m=-1;for(;(m=i.data.indexOf(pe,m+1))!==-1;)u.push({type:7,index:o}),m+=pe.length-1}o++}}static createElement(e,n){let r=Me.createElement("template");return r.innerHTML=e,r}};function De(t,e,n=t,r){if(e===O)return e;let i=r!==void 0?n._$Co?.[r]:n._$Cl,o=lt(e)?void 0:e._$litDirective$;return i?.constructor!==o&&(i?._$AO?.(!1),o===void 0?i=void 0:(i=new o(t),i._$AT(t,n,r)),r!==void 0?(n._$Co??=[])[r]=i:n._$Cl=i),i!==void 0&&(e=De(t,i._$AS(t,e.values),i,r)),e}var kt=class{constructor(e,n){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:n},parts:r}=this._$AD,i=(e?.creationScope??Me).importNode(n,!0);Ne.currentNode=i;let o=Ne.nextNode(),a=0,d=0,u=r[0];for(;u!==void 0;){if(a===u.index){let h;u.type===2?h=new We(o,o.nextSibling,this,e):u.type===1?h=new u.ctor(o,u.name,u.strings,this,e):u.type===6&&(h=new Tt(o,this,e)),this._$AV.push(h),u=r[++d]}a!==u?.index&&(o=Ne.nextNode(),a++)}return Ne.currentNode=Me,i}p(e){let n=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(e,r,n),n+=r.strings.length-2):r._$AI(e[n])),n++}},We=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,n,r,i){this.type=2,this._$AH=c,this._$AN=void 0,this._$AA=e,this._$AB=n,this._$AM=r,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,n=this._$AM;return n!==void 0&&e?.nodeType===11&&(e=n.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,n=this){e=De(this,e,n),lt(e)?e===c||e==null||e===""?(this._$AH!==c&&this._$AR(),this._$AH=c):e!==this._$AH&&e!==O&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Er(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==c&&lt(this._$AH)?this._$AA.nextSibling.data=e:this.T(Me.createTextNode(e)),this._$AH=e}$(e){let{values:n,_$litType$:r}=e,i=typeof r=="number"?this._$AC(e):(r.el===void 0&&(r.el=dt.createElement(Pr(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===i)this._$AH.p(n);else{let o=new kt(i,this),a=o.u(this.options);o.p(n),this.T(a),this._$AH=o}}_$AC(e){let n=Ar.get(e.strings);return n===void 0&&Ar.set(e.strings,n=new dt(e)),n}k(e){kn(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,r,i=0;for(let o of e)i===n.length?n.push(r=new t(this.O(at()),this.O(at()),this,this.options)):r=n[i],r._$AI(o),i++;i<n.length&&(this._$AR(r&&r._$AB.nextSibling,i),n.length=i)}_$AR(e=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);e!==this._$AB;){let r=kr(e).nextSibling;kr(e).remove(),e=r}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},Fe=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,n,r,i,o){this.type=1,this._$AH=c,this._$AN=void 0,this.element=e,this.name=n,this._$AM=i,this.options=o,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=c}_$AI(e,n=this,r,i){let o=this.strings,a=!1;if(o===void 0)e=De(this,e,n,0),a=!lt(e)||e!==this._$AH&&e!==O,a&&(this._$AH=e);else{let d=e,u,h;for(e=o[0],u=0;u<o.length-1;u++)h=De(this,d[r+u],n,u),h===O&&(h=this._$AH[u]),a||=!lt(h)||h!==this._$AH[u],h===c?e=c:e!==c&&(e+=(h??"")+o[u+1]),this._$AH[u]=h}a&&!i&&this.j(e)}j(e){e===c?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},$t=class extends Fe{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===c?void 0:e}},xt=class extends Fe{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==c)}},St=class extends Fe{constructor(e,n,r,i,o){super(e,n,r,i,o),this.type=5}_$AI(e,n=this){if((e=De(this,e,n,0)??c)===O)return;let r=this._$AH,i=e===c&&r!==c||e.capture!==r.capture||e.once!==r.once||e.passive!==r.passive,o=e!==c&&(r===c||i);i&&this.element.removeEventListener(this.name,this,r),o&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},Tt=class{constructor(e,n,r){this.element=e,this.type=6,this._$AN=void 0,this._$AM=n,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(e){De(this,e)}},Or={M:yn,P:pe,A:wn,C:1,L:Lr,R:kt,D:Er,V:De,I:We,H:Fe,N:xt,U:St,B:$t,F:Tt},Do=vn.litHtmlPolyfillSupport;Do?.(dt,We),(vn.litHtmlVersions??=[]).push("3.3.3");var Ir=(t,e,n)=>{let r=n?.renderBefore??e,i=r._$litPart$;if(i===void 0){let o=n?.renderBefore??null;r._$litPart$=i=new We(e.insertBefore(at(),o),o,void 0,n??{})}return i._$AI(t),i};var xn=globalThis,ae=class extends ue{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Ir(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return O}};ae._$litElement$=!0,ae.finalized=!0,xn.litElementHydrateSupport?.({LitElement:ae});var Fo=xn.litElementPolyfillSupport;Fo?.({LitElement:ae});(xn.litElementVersions??=[]).push("4.2.2");var Y={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},_e=t=>(...e)=>({_$litDirective$:t,values:e}),le=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,n,r){this._$Ct=e,this._$AM=n,this._$Ci=r}_$AS(e,n){return this.update(e,n)}update(e,n){return this.render(...n)}};var{I:Ho}=Or,Nr=t=>t;var Dr=t=>t.strings===void 0,Mr=()=>document.createComment(""),je=(t,e,n)=>{let r=t._$AA.parentNode,i=e===void 0?t._$AB:e._$AA;if(n===void 0){let o=r.insertBefore(Mr(),i),a=r.insertBefore(Mr(),i);n=new Ho(o,a,t,t.options)}else{let o=n._$AB.nextSibling,a=n._$AM,d=a!==t;if(d){let u;n._$AQ?.(t),n._$AM=t,n._$AP!==void 0&&(u=t._$AU)!==a._$AU&&n._$AP(u)}if(o!==i||d){let u=n._$AA;for(;u!==o;){let h=Nr(u).nextSibling;Nr(r).insertBefore(u,i),u=h}}}return n},be=(t,e,n=t)=>(t._$AI(e,n),t),Uo={},Rt=(t,e=Uo)=>t._$AH=e,Fr=t=>t._$AH,At=t=>{t._$AR(),t._$AA.remove()};var Hr=(t,e,n)=>{let r=new Map;for(let i=e;i<=n;i++)r.set(t[i],i);return r},B=_e(class extends le{constructor(t){if(super(t),t.type!==Y.CHILD)throw Error("repeat() can only be used in text expressions")}dt(t,e,n){let r;n===void 0?n=e:e!==void 0&&(r=e);let i=[],o=[],a=0;for(let d of t)i[a]=r?r(d,a):a,o[a]=n(d,a),a++;return{values:o,keys:i}}render(t,e,n){return this.dt(t,e,n).values}update(t,[e,n,r]){let i=Fr(t),{values:o,keys:a}=this.dt(e,n,r);if(!Array.isArray(i))return this.ut=a,o;let d=this.ut??=[],u=[],h,g,m=0,f=i.length-1,_=0,w=o.length-1;for(;m<=f&&_<=w;)if(i[m]===null)m++;else if(i[f]===null)f--;else if(d[m]===a[_])u[_]=be(i[m],o[_]),m++,_++;else if(d[f]===a[w])u[w]=be(i[f],o[w]),f--,w--;else if(d[m]===a[w])u[w]=be(i[m],o[w]),je(t,u[w+1],i[m]),m++,w--;else if(d[f]===a[_])u[_]=be(i[f],o[_]),je(t,i[m],i[f]),f--,_++;else if(h===void 0&&(h=Hr(a,_,w),g=Hr(d,m,f)),h.has(d[m]))if(h.has(d[f])){let E=g.get(a[_]),x=E!==void 0?i[E]:null;if(x===null){let L=je(t,i[m]);be(L,o[_]),u[_]=L}else u[_]=be(x,o[_]),je(t,i[m],x),i[E]=null;_++}else At(i[f]),f--;else At(i[m]),m++;for(;_<=w;){let E=je(t,u[w+1]);be(E,o[_]),u[_++]=E}for(;m<=f;){let E=i[m++];E!==null&&At(E)}return this.ut=a,Rt(t,u),O}});var Ur="important",zo=" !"+Ur,Q=_e(class extends le{constructor(t){if(super(t),t.type!==Y.ATTRIBUTE||t.name!=="style"||t.strings?.length>2)throw Error("The `styleMap` directive must be used in the `style` attribute and must be the only part in the attribute.")}render(t){return Object.keys(t).reduce((e,n)=>{let r=t[n];return r==null?e:e+`${n=n.includes("-")?n:n.replace(/(?:^(webkit|moz|ms|o)|)(?=[A-Z])/g,"-$&").toLowerCase()}:${r};`},"")}update(t,[e]){let{style:n}=t.element;if(this.ft===void 0)return this.ft=new Set(Object.keys(e)),this.render(e);for(let r of this.ft)e[r]==null&&(this.ft.delete(r),r.includes("-")?n.removeProperty(r):n[r]=null);for(let r in e){let i=e[r];if(i!=null){this.ft.add(r);let o=typeof i=="string"&&i.endsWith(zo);r.includes("-")||o?n.setProperty(r,o?i.slice(0,-11):i,o?Ur:""):n[r]=i}}return O}});var D=_e(class extends le{constructor(t){if(super(t),t.type!==Y.PROPERTY&&t.type!==Y.ATTRIBUTE&&t.type!==Y.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!Dr(t))throw Error("`live` bindings can only contain a single expression")}render(t){return t}update(t,[e]){if(e===O||e===c)return e;let n=t.element,r=t.name;if(t.type===Y.PROPERTY){if(e===n[r])return O}else if(t.type===Y.BOOLEAN_ATTRIBUTE){if(!!e===n.hasAttribute(r))return O}else if(t.type===Y.ATTRIBUTE&&n.getAttribute(r)===e+"")return O;return Rt(t),e}});var Sn="parcels";function X(t,e,n){return t.callService(Sn,e,n,void 0,!1)}async function zr(t,e,n){let i=(await t.callService(Sn,e,n,void 0,!1,!0))?.response;if(typeof i!="object"||i===null)return null;let o=i.parcel_id;return typeof o=="string"&&o!==""?o:null}function j(t,e,n={}){return t.callWS({...n,type:`${Sn}/${e}`})}var he={amazon:"Amazon Logistics",asendia:"Asendia",bpost:"bpost",brt:"BRT",cainiao:"Cainiao",chronopost:"Chronopost",colissimo:"Colissimo",correos:"Correos",correos_express:"Correos Express",ctt:"CTT",ctt_expresso:"CTT Expresso",deutsche_post:"Deutsche Post",dhl:"DHL",dpd:"DPD",evri:"Evri",fedex:"FedEx",gls:"GLS",hermes:"Hermes",inpost:"InPost",la_poste:"La Poste",mondial_relay:"Mondial Relay",mrw:"MRW",nacex:"Nacex",paack:"Paack",postnl:"PostNL",poste_italiane:"Poste Italiane",royal_mail:"Royal Mail",sda:"SDA",seur:"SEUR",tnt:"TNT",ups:"UPS",usps:"USPS",vinted_go:"Vinted Go",yunexpress:"YunExpress",other:"Other"};function Et(){return Object.entries(he).filter(([t])=>t!=="other").map(([t,e])=>({id:t,name:e})).sort((t,e)=>t.name.localeCompare(e.name,"en",{sensitivity:"base"})).concat([{id:"other",name:he.other??"Other"}])}function Br(t){return Object.hasOwn(he,t)?he[t]??t:t}var s={weekCardName:"Parcels week",weekCardDescription:"A Monday to Sunday calendar of your parcel deliveries.",listCardName:"Parcels without a date",listCardDescription:"Active parcels that don't have a delivery date yet.",todayCardName:"Parcels today",todayCardDescription:"Today's deliveries and pickups, and the next delivery. Hides while there's nothing.",reviewCardName:"Parcels review",reviewCardDescription:"E-mails and possible duplicates that need a decision. Shown to administrators, and to others while one of their private parcels may be a duplicate.",defaultWeekTitle:"Parcels",defaultListTitle:"No date yet",defaultReviewTitle:"Parcels review",defaultTodayTitle:"Today",todayNothing:"Nothing today",todayNext:"Next",todayNextMore:"+{count} that day",todayHiddenNote:"Hidden on the dashboard while there's nothing today and nothing next.",tomorrow:"Tomorrow",loading:"Loading parcels\u2026",loadError:"Couldn't load parcels: {message}",refreshError:"Couldn't update parcels: {message}",unknownError:"Unknown error",close:"Close",cancel:"Cancel",save:"Save",dismissMessage:"Dismiss message",configInvalid:"Invalid configuration: expected a map of options.",configTitle:'Invalid configuration: "title" must be text.',configShowArchived:'Invalid configuration: "show_archived" must be true or false.',configPerson:'Invalid configuration: "person" must be a person, such as person.alex.',configHideWhenEmpty:'Invalid configuration: "hide_when_empty" must be true or false.',configAppearance:'Invalid configuration: "appearance" must be card or plain.',previousWeek:"Previous week",nextWeek:"Next week",today:"Today",goToToday:"Go to the current week",weekNavigation:"Week navigation",weekOf:"Week of {range}",refresh:"Check mailboxes now",refreshFailed:"Couldn't check the mailboxes: {message}",addParcel:"Add parcel",calendarFeed:"Deliveries in your phone's calendar",feedTitle:"Deliveries in your calendar",feedIntro:"Your phone's calendar can show the deliveries you see here: Apple Calendar, Google Calendar and Outlook subscribe to a private link, which Parcels keeps up to date.",feedWhat:"Each delivery shows its shop, carrier, status, time window and pickup point, never its tracking number or PIN. Someone else's private parcels aren't in it.",feedItemsOn:'Item names are included, as "Show item names on the lock screen and in calendars" is on in the Parcels options.',feedItemsOff:"Item names aren't included.",feedPrivacy:"Anyone with the link can see these deliveries without signing in, so keep it to yourself. You can make a new link or stop sharing here at any time.",feedLoading:"Loading your link\u2026",feedCreate:"Make a link",feedLink:"Your calendar link",feedCopy:"Copy link",feedCopied:"Copied. Paste it in your calendar app.",feedCopyFailed:"Couldn't copy automatically. The link is selected, so you can copy it yourself.",feedHowTitle:"Adding it to a calendar",feedHowApple:"iPhone and iPad: in Settings, Apps \u203A Calendar \u203A Calendar Accounts \u203A Add Account \u203A Other \u203A Add Subscribed Calendar, then paste the link. Mac: in Calendar, File \u203A New Calendar Subscription.",feedHowGoogle:"Google Calendar: on a computer, in Google Calendar, Other calendars \u203A + \u203A From URL, then paste the link. Google can take hours to show changes.",feedHowOutlook:"Outlook: Add calendar \u203A Subscribe from web, then paste the link.",feedReach:"Calendar apps fetch the link from Home Assistant, so your phone must reach this address. Google and Outlook fetch it from their servers, so for them it must be reachable from the internet.",feedNoUrl:"Home Assistant doesn't know its own address, so this is the one this browser uses. Set Home Assistant's URLs in Settings \u203A System \u203A Network.",feedReset:"New link",feedResetAsk:"Make a new link? The current one stops working: calendars that use it stop updating until you give them the new one.",feedResetDone:"New link made. The old one no longer works.",feedDelete:"Stop sharing",feedDeleteAsk:"Stop sharing? The link stops working, and calendars that use it stop updating. Remove the calendar from them too.",feedDeleteDone:"Sharing stopped. The link no longer works.",noDeliveriesThisWeek:"No deliveries this week",noDeliveriesThisDay:"No deliveries",filterLabel:"Show parcels",filterAll:"All",filterActive:"Active",filterRecent:"Recent",filterRecentHint:"Changed or expected this week",filterCompleted:"Completed",filterAttention:"Needs attention",filterAttentionHint:"Late, past their delivery window, without news for days, or delayed",filterEmptyWeek:"Nothing to show this week with this filter",filterNote:"Filter: {filter}",filterShowAll:"Show all",todayTag:"Today",lateGroup:"Late",lateExpected:"Late \xB7 expected {date}",lateSince:"Late \xB7 since {date}",lateExpectedLabel:"Late, expected {date}",lateSinceLabel:"Late since {date}",attentionOne:"1 needs attention",attentionMany:"{count} need attention",attentionLabel:"Show the parcels that need attention",attentionLaterOne:"1 more in a later week",attentionLater:"{count} more in later weeks",attentionLaterLabel:"Go to the first later week with a parcel that needs attention",windowMissed:"Window missed",windowMissedAt:"Window missed \xB7 {window}",windowMissedLabel:"Delivery window missed",windowMissedAtLabel:"Delivery window {window} missed",stuckOne:"No news for 1 working day",stuckDays:"No news for {count} working days",stuckNoDays:"No news for a while",delayed:"Delayed",noticeWindowMissed:"It was expected today, {window}, and isn't delivered yet.",noticeLate:"It was expected on {date} and isn't delivered yet.",noticeLateSince:"A delivery was missed or there was a problem on {date}, and it isn't delivered yet.",noticeStuck:"{stuck}: the last came {when}. The carrier's tracking may know more.",noticeStuckNoWhen:"{stuck}. The carrier's tracking may know more.",noticeDelayed:"The carrier said it's delayed ({when}).",noticeDelayedNoWhen:"The carrier said it's delayed.",estimated:"Estimated {date}",estimatedOn:"estimated {date}",estimateShopCarrier:"{count} earlier deliveries by {carrier} from this shop",estimateCarrier:"{count} earlier deliveries by {carrier}",estimateShop:"{count} earlier deliveries from this shop",estimateThisCarrier:"this carrier",estimateSameDay:"the same day",estimateOneDay:"1 working day",estimateDays:"{count} working days",estimateDayRange:"{low}\u2013{high} working days",estimateAfterShipping:"after shipping",estimateAfterOrder:"after the order",estimateReason:"From {deliveries}, which mostly took {days} {after}.",attentionReviewOne:"1 to review",attentionReview:"{count} to review",attentionReviewLabel:"Go to Needs review",reviewCardMissing:"Add the Parcels review card to this page to see what needs review.",privateParcel:"Private parcel",unnamedParcel:"Parcel",packages:"{count} packages",carrierNotKnown:"Carrier not known yet",carrierNotKnownLabel:"carrier not known yet",carrierIs:"carrier {carrier}",hasCode:"PIN in the details",pin:"PIN {code}",unknownSeller:"Unknown seller",itemsCount:"{count} items",itemsNotKnown:"Items not known yet",possibly:"Possibly: {items}",possiblyOr:" or ",itemsMore:"{name} +{count}",possibleMatches:"Possibly the same package as",possibleHintOrderMany:"Not confirmed: the carrier's e-mails for these deliveries don't name an order. Merge the one this package came in, or rule out the others.",possibleHintOrderOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge it if this package came in it, or rule it out.",possibleHintDeliveryMany:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order that came in it, or rule out the others.",possibleHintDeliveryOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order if it came in it, or rule it out.",possibleHintStemMany:"Not confirmed: this parcel's e-mails name only a shipment that several packages share. Merge the package they're about, or rule out the others.",possibleHintStemOne:"Not confirmed: this parcel's e-mails name only a shipment reference. Merge the package if they're about it, or rule it out.",possibleHintShipment:"Not confirmed: an e-mail names only the shipment this package is part of. Merge it if it's about this package, or rule it out.",possibleHintAmazonMany:"Not confirmed: Amazon's tracking fits these deliveries equally well. Merge the one this package came in, or rule out the others.",possibleHintAmazonOne:"Not confirmed: Amazon's tracking fits this delivery's times. Merge it if this package came in it, or rule it out.",possibleHintAmazonDeliveryMany:"Not confirmed: Amazon's tracking of these orders fits this delivery's times. Merge the ones that came in it, and rule out the rest.",possibleHintAmazonDeliveryOne:"Not confirmed: Amazon's tracking of this order fits this delivery's times. Merge the order if it came in it, or rule it out.",possibleHintSameOrderMany:"Not confirmed: these name the same order, which may come in more than one package. Merge the one about this package, or rule out the others.",possibleHintSameOrderOne:"Not confirmed: both name the same order, which may come in more than one package. Merge it if it's about the same package, or rule it out.",candidateEmail:"1 e-mail from {name}",candidateEmails:"{count} e-mails from {name}",candidateUpdate:"1 update from {name}",candidateUpdates:"{count} updates from {name}",candidateMore:"+{count} more",carrierEmailsNoItems:"Carrier e-mails don't list items",trackingNoItems:"Tracking updates don't list items",couldAlsoBe:"Could also be: {list}",couldAlsoBeOrder:"{items} (order {tail})",notThisOne:"Not this one",notThisOneLabel:"{candidate} isn't {title}",aiBadge:"AI",aiBadgeLabel:"found by the local AI",aiFilledLabel:"details filled in by the local AI",privateLabel:"private",autoMerged:"Auto-merged \u2014 check",autoMergedLabel:"merged automatically, please check",undo:"Undo",undoMergeLabel:"Undo the automatic merge of {title}",undoFailed:"Couldn't undo the merge: {message}",keep:"Keep",keepMergeLabel:"Keep the automatic merge of {title}",keepFailed:"Couldn't keep the merge: {message}",inferred:"Delivery inferred \u2014 check",inferredLabel:"delivery inferred, please check",undoInferredLabel:"Undo the inferred delivery of {title}",undoInferredFailed:"Couldn't undo the delivery: {message}",keepInferredLabel:"Keep the inferred delivery of {title}",keepInferredFailed:"Couldn't keep the delivery: {message}",handDeliveredNotice:"Marked delivered by hand. Undo if it hasn't arrived.",undoHandDeliveredLabel:"Undo marking {title} delivered",notMineNotice:"Archived as not for this home, with a notification's Not mine button. Undo brings it back.",undoNotMineLabel:"Undo archiving {title} as not mine",notMineLine:"Not for this home:",notMineOpenLabel:"{title}, not for this home",notMineOpenTitle:"Open its details, where Undo brings it back",awaitingNumber:"No tracking number from the shop",awaitingNumberLabel:"no tracking number from the shop",awaitingNumberNotice:"No tracking number from the shop. Find it on the shop's order page, then add it here.",awaitingNumberNoLinkNotice:"No tracking number from the shop. Find it in your account on the shop's website, then add it here.",openOrderPage:"Open order page",openOrderPageLabel:"Open the order page of {title}",addTrackingNumber:"Add tracking number",addTrackingNumberLabel:"Add a tracking number to {title}",addTrackingNumberHint:"Parcels finds the carrier from the number.",continuesBefore:"started before this week",continuesAfter:"continues after this week",deliveredOn:"delivered {date}",returnedOn:"returned {date}",expectedOn:"expected {date}",readyForPickupSince:"ready for pickup since {date}",statusOn:"{status} on {date}",windowFrom:"from {time}",windowUntil:"until {time}",noUndatedParcels:"Every active parcel has a delivery date.",noUndatedMatch:"No parcels without a date match this filter.",tabReview:"Needs review",tabFiltered:"Filtered",tabCount:"{label} ({count})",possibleDuplicate:"Possible duplicate",suggestionTitle:"Same parcel as {parcel}?",suggestionHint:"Merge the parcel that is the same one, or keep them apart.",reasonIs:"Reason: {reason}",mergeSuggested:"Merge",mergeSuggestedLabel:"Merge {candidate} into {title}",keepApart:"Keep apart",keepApartLabel:"Keep {title} apart from these parcels",reviewDoneMerged:"Merged. Nothing else to review.",reviewDoneKeptApart:"Kept apart. Nothing else to review.",reviewDoneNothing:"Nothing else to review.",reviewTabs:"Review lists",emptyReview:"Nothing to review.",emptyFiltered:"No filtered e-mails.",filteredHint:"E-mails the local AI classed as not about a parcel, and e-mails removed from a parcel in its details. Restore reads one again.",receivedOn:"Received {date}",noSubject:"(no subject)",mailboxOf:"Mailbox: {owner}",unverifiedSender:"Unverified sender",unverifiedSenderHint:"This e-mail didn't pass the sender checks (DKIM/DMARC). Make sure it's genuine before you accept it.",aiSuggestionLabel:"read by the local AI",suggestion:"Suggestion",noSuggestion:"No suggestion. Use Edit to enter the details yourself.",accept:"Accept",acceptWithChanges:"Accept with changes",edit:"Edit",dismiss:"Dismiss",trustSender:"Trust this sender",trustSenderHint:"Treat e-mails from {domain} as a known sender from now on",trustQuestion:"Trust {domain}? This e-mail failed the sender checks, and anyone can send e-mail that claims to come from {domain}. Its e-mails waiting here will be added as they are.",trustConfirm:"Trust {domain}",trustedSenderNote:"You trust {domain}, but this e-mail failed the sender checks. Make sure it's genuine before you accept it.",trustDone:"Trusted {domain}.",trustDoneWith:"Trusted {domain}: {parts}.",trustAddedOne:"added 1 e-mail",trustAddedMany:"added {count} e-mails",trustRecheckOne:"reading 1 e-mail again",trustRecheckMany:"reading {count} e-mails again",trustKeptOne:"1 still needs review",trustKeptMany:"{count} still need review",listAnd:"{list} and {last}",unreadOne:"Couldn't read 1 e-mail",unreadMany:"Couldn't read {count} e-mails",unreadFrom:"{unread}, from {senders}.",unreadOthers:"others",unreadUnknownOne:"an unknown sender",unreadUnknownMany:"unknown senders",unreadHint:"Parcels tried each one several times over a few days. Try again reads them now; Dismiss leaves them unread.",unreadNewest:"Newest received {date}",unreadRetryHint:"Read these e-mails again now",unreadDismissHint:"Leave these e-mails unread. Parcels won't try them again.",retryDoneWith:"Tried again: {parts}.",retryNothing:"No e-mails were waiting to be read again.",retryReadOne:"read 1 e-mail",retryReadMany:"read {count} e-mails",retryFailedOne:"1 still couldn't be read",retryFailedMany:"{count} still couldn't be read",retryGoneOne:"1 is no longer in the mailbox",retryGoneMany:"{count} are no longer in the mailbox",senderChecks:"Sender check details",failedChecks:"Checks the AI answer failed",aiNotes:"Notes on the AI answer",aiNotesHint:"What Parcels changed in the answer while checking it. These aren't failed checks.",checkHeaders:"Authentication headers",checkServers:"Servers, in order",checkNoServer:"(no name)",checkOriginals:"Renamed by the mail provider",checkUsed:"Header used",checkUsedNone:"None",checkUsedHeader:"Header {n}",checkNoResult:"none",ignoreSender:"Ignore this sender",ignoreSenderHint:"Skip e-mails from {domain} from now on",ignoreQuestion:"Ignore every e-mail from {domain}? Parcels stops reading its e-mails, including news about parcels already added, and removes its e-mails from Needs review and Filtered. You can stop ignoring it under Filtered.",ignoreConfirm:"Ignore {domain}",dismissKnownHint:"Remove only this e-mail. Parcels keeps reading the other e-mails from {domain}.",dismissFreeMailHint:"Remove only this e-mail. Anyone can send e-mail from {domain}, so Parcels can't trust or ignore it.",ignoredSenders:"Ignored senders",ignoredSendersHint:"Parcels doesn't read e-mails from these senders. Stop ignoring one to read its recent e-mails again.",stopIgnoring:"Stop ignoring",stopIgnoringLabel:"Stop ignoring {domain}",unignoreDone:"Stopped ignoring {domain}. Parcels reads its recent e-mails again.",ignoreDone:"Parcels now ignores {domain}. You can stop ignoring it under Filtered.",restore:"Restore",clear:"Clear",clearHint:"Remove this e-mail from the list. It won't be read again.",clearAll:"Clear all",clearAllQuestion:"Clear all filtered e-mails? They won't be read again.",aiQueueOne:"1 e-mail waiting for the local AI",aiQueueMany:"{count} e-mails waiting for the local AI",aiQueueMinutes:"{queue}, about {minutes} min",aiQueueHours:"{queue}, about {hours} h",fieldKind:"Type",fieldMerchant:"Merchant",fieldCarrier:"Carrier",fieldTrackingNumber:"Tracking number",fieldTrackingNumbers:"Tracking numbers",fieldOrderNumbers:"Order numbers",fieldReference:"Shipment reference",fieldEtaStart:"Expected from",fieldEtaEnd:"Expected until",fieldWindowStart:"Time window from",fieldWindowEnd:"Time window until",fieldPickupPoint:"Pickup point",fieldPickupCode:"PIN or pickup code",fieldItems:"Items",fieldPrivate:"Private (only the owners can see it)",fieldReturnReminder:"Remind everyone 2 days before the return window closes",fieldReportReminder:"Remind everyone before the last day to report a problem",returnBy:"Return by",reportBy:"Report a problem by",returnLastDay:"last day",returnOneDayLeft:"1 day left",returnDaysLeft:"{count} days left",returnTypicalHint:"Typical for this shop; its own terms decide.",reportTypicalHint:"The marketplace's time to report a problem with the item, from its delivery; its own terms decide.",hintList:"Separate with commas or new lines.",hintItems:"One per line.",carrierAuto:"Detect automatically",carrierUnknown:"Unknown",details:"Parcel details",status:"Status",sinceDate:"since {date}",reportedDate:"reported {date}",dateNotKnown:"Date not known",dateNotKnownInline:"date not known",dayTimeNotKnown:"{day}, time not known",carrier:"Delivered by",notKnownYet:"Not known yet",trackOnline:"Track on the carrier's site",manageDelivery:"Manage delivery",trackLive:"Track live",openOrder:"Open order",openOrders:"Open your orders",opensInNewTab:"(opens in a new tab)",trackingNumber:"Tracking number",copy:"Copy",copyTrackingNumber:"Copy the tracking number",copied:"Copied.",copyFailed:"Couldn't copy automatically. The number is selected, so you can copy it yourself.",merchant:"Merchant",seller:"Sold by",parcelAppName:"Name in the Parcel app",orders:"Orders",references:"Shipment reference",items:"Items",expected:"Expected",nextAttempt:"Next attempt",timeWindow:"Time window",pickupPoint:"Pickup point",collectBy:"Collect by",pickupCode:"PIN or pickup code",packagesInShipment:"Packages",showPackage:"Show package {name}",showParcel:"Show parcel {name}",parcelId:"Parcel ID",delivered:"Delivered",timeline:"Timeline",noTimeline:"No events yet.",homeTwice:"{note} twice",homeTimes:"{note} {count} times",provisional:"Provisional",provisionalHint:"Made from an order e-mail. It's completed when the shipping e-mail arrives.",archived:"Archived",private:"Private",loadingDetails:"Loading details\u2026",detailsError:"Couldn't load the details: {message}",retry:"Try again",notFound:"This parcel no longer exists.",aiNotice:"Found by the local AI. Check the details, then confirm them.",aiFilledNotice:"Some details were filled in by the local AI. Check them, then confirm.",confirm:"Confirm",confirmLabel:"Confirm the details the local AI found",confirmFilledLabel:"Confirm the details the local AI filled in",mergedNotice:"Merged automatically ({reason}). Check that it's one parcel.",mergedNoticeNoReason:"Merged automatically. Check that it's one parcel.",mergedNoticeItems:"Merged automatically ({reason}), though its e-mails list different items. Check that it's one parcel.",mergedNoticeNoReasonItems:"Merged automatically, though its e-mails list different items. Check that it's one parcel.",inferredNotice:"Probably delivered: another parcel from this shop was delivered around the expected day. Undo if it hasn't arrived.",inferredQuietNotice:"Probably delivered: no news for three weeks. Undo if it hasn't arrived.",inferredShipmentNotice:"Probably delivered: another package of this shipment was delivered. Undo if it hasn't arrived.",markDelivered:"Mark delivered",editDate:"Edit date",checkAgain:"Check again",checkingAgain:"Checking\u2026",checkAgainHint:"Read this parcel's e-mails again, and let the local AI look for what's missing",checkAgainReadOne:"Read 1 e-mail again.",checkAgainReadMany:"Read {count} e-mails again.",checkAgainGoneOne:"1 e-mail is no longer in the mailbox.",checkAgainGoneMany:"{count} e-mails are no longer in the mailbox.",checkAgainFailedOne:"1 e-mail couldn't be downloaded or read; try again later.",checkAgainFailedMany:"{count} e-mails couldn't be downloaded or read; try again later.",checkAgainNoEmails:"This parcel has no e-mails to read again.",checkAgainQueuedOne:"The local AI is checking 1 e-mail.",checkAgainQueuedMany:"The local AI is checking {count} e-mails.",checkAgainSuggest:"What it finds waits under Needs review.",checkAgainAuto:"What it finds is added to this parcel.",checkAgainNothingForAi:"There was nothing for the local AI to fill in.",checkAgainAiOff:"The local AI is off.",mergeWith:"Merge with\u2026",split:"Split\u2026",archive:"Archive",actions:"Actions",mergeIntro:"Choose the parcel to merge into this one. Likely matches come first.",mergeChoose:"Parcel",mergeConfirm:"Merge",mergeChooseFirst:"Choose a parcel first.",mergeSearch:"Search",mergeSearchPlaceholder:"Shop, item, order, number or carrier",mergeShowOlder:"Show older ({count})",mergeNoMatch:"No parcel matches the search.",noMergeCandidates:"There are no other parcels to merge with.",amazonTracking:"Amazon's tracking: delivered {when}",amazonTrackingAt:"Amazon's tracking: delivered {when} \xB7 {place}",amazonRulesOut:"Amazon's tracking rules this out: delivered at another time",amazonPointsElsewhere:"Amazon's tracking points to another package",numberTail:"No. {tail}",orderTail:"Order {tail}",splitIntro:"Choose what to move to a new parcel.",splitConfirm:"Split off",splitHint:"Choose at least one, but not all of them.",archiveQuestion:"Archive this parcel? It no longer counts as active.",dateEndBeforeStart:"The end date is before the start date.",dateEndWithoutStart:"Set a start date too.",windowEndBeforeStart:"The time window must end after it starts.",actionFailed:"That didn't work: {message}",dayAtTime:"{day} at {time}",originsTitle:"E-mails ({count})",originsAndUpdatesTitle:"E-mails and updates ({count})",originsHint:"What each e-mail and source said and added to this parcel, oldest first.",originEmail:"E-mail",originEdits:"Changed by hand",factShop:"Shop: {name}",factSeller:"Sold by {name}",factSentBy:"Sent by {name}",factShipment:"Shipment {n}/{total}",factCarrierNumber:"{carrier} No. {tail}",factReference:"Reference {tail}",factPickup:"Pickup: {place}",factName:"Name: {name}",originItems:"Items",originAiAll:"read by the local AI",originAiPart:"partly read by the local AI",originRepeats:"{count} more from {sender}",originRepeatsLatest:"latest: {said}",moveToNewParcel:"Move to a new parcel",moveToNewParcelLabel:"Move to a new parcel: {row}",removeFromParcels:"Remove from Parcels",removeFromParcelsLabel:"Remove from Parcels: {row}",splitBlockedNothingLeft:"Can't move: nothing else would be left in this parcel.",splitBlockedShared:"Can't move: it shares the tracking number or shipment with other e-mails here.",splitBlockedOther:"Can't move this one to a new parcel.",movedNotice:"Moved to a new parcel.",movedBackNotice:"Moved back into this parcel.",mergeUndoneNotice:"Merge undone.",removedNotice:"Removed from Parcels. It's listed under Filtered in Needs review.",removedGoneNotice:"Removed from Parcels. Nothing else was left in this parcel, so it's gone. Undo reads the e-mail again.",restoredNotice:"Restored. The e-mail was read again.",restoredElsewhereNotice:"Restored. The e-mail was read again into another parcel.",restoredReviewNotice:"Restored. The e-mail is no longer in the mailbox, so it waits under Needs review.",restoredNoParcelNotice:"Restored. The e-mail was read again, but it isn't part of a parcel now. Look under Needs review.",showOtherParcel:"Show",showOtherParcelLabel:"Show that parcel",removedFromParcel:"Removed from a parcel",addTitle:"Add parcel",addSubmit:"Add",trackingRequired:"Enter a tracking number.",trackingInvalid:"Enter a tracking number of 5 to 40 letters and digits, with at least one digit.",returnBadge:"Return",privateReturn:"Private return",returnTo:"Return to {merchant}",returnPlain:"Return",returnPickup:"Return pickup",returnPickedUp:"Return picked up",returnReceived:"Received by the shop",returnStarted:"Return started",pickupOn:"pickup {date}",pickedUpOn:"picked up {date}",returnStartedOn:"started {date}",receivedByShopLabel:"received by the shop",pickupRuleEmail:"date from the e-mail",pickupRuleNextWorkingDay:"the e-mail says the next working day",pickupRuleAssumed:"usually the working day after the e-mail",returnDetails:"Return details",pickup:"Pickup",returnStartedDay:"Started",returnCarrier:"Carrier",returnSentBackFrom:"Original delivery",returnEmails:"E-mails",returnId:"Return ID",returnNotFound:"This return no longer exists.",returnHint:"Items you send back to a shop. Their parcel keeps its delivery; the return shows on its pickup day.",returnPickedUpAt:"Picked up",markPickedUp:"Mark picked up",undoPickedUpLabel:"Undo marking the return to {title} picked up",removeReturn:"Remove",removeReturnQuestion:"Remove this return? Its e-mails won't be read again, and a delivery worked out only from it is undone.",inferredReturnNotice:"Probably delivered: you're sending its items back. Undo if it hasn't arrived."},Wr={ordered:"Ordered",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",exception:"Problem with delivery",ready_for_pickup:"Ready for pickup",returned:"Returned to sender",cancelled:"Cancelled"},jr={neighbour:"with a neighbour",mailbox:"in the mailbox",door:"at the door",reception:"at reception",garage:"in the garage",locker:"in a locker"},Ct={order:"Order confirmation",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",ready_for_pickup:"Ready for pickup",delayed:"Delayed",customs:"Held at customs",return:"Returned to sender",customer_return:"Return pickup",cancelled:"Cancelled",code:"Delivery code",not_parcel:"Not about a parcel",unknown:"Unknown"},Kr={parser:"E-mail",ai:"Local AI",manual:"Added by hand",seventeentrack:"17TRACK",parcelapp:"Parcel app",inferred:"Inferred from another delivery",inferred_return:"Inferred from a return",inferred_shipment:"Inferred from another package",quiet:"No news for three weeks",home:"Home Assistant"},Gr={doorbell:"Doorbell rang",camera:"Package seen",sensor:"Sensor triggered"},qr={unknown_sender:"Unknown sender",not_aligned:"The sender's domain isn't authenticated (DKIM/DMARC)",no_auth_header:"No authentication results in the e-mail",untrusted_authserv:"Authentication results from an unknown server",multiple_auth_results:"More than one set of authentication results, so it can't tell which is real",low_confidence:"Not sure about the details",unknown_format:"Unknown e-mail format",ai_suggestion:"Read by the local AI",ai_fill:"The local AI found details the parser missed",ai_unavailable:"The local AI wasn't available",ai_timeout:"The local AI took too long on this e-mail",ai_rejected:"The local AI's answer didn't pass the checks",restored:"Moved back from Filtered"},Vr={not_a_mapping:"The answer isn't a JSON object. Nothing in it is used.",kind_invalid:"The kind is missing, or isn't a kind Parcels knows. Nothing in the answer is used.",merchant_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',carrier_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',order_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_point_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_code_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_invalid:"The field is neither a list nor a text.",order_numbers_invalid:"The field is neither a list nor a text.",items_invalid:"The field is neither a list nor a text.",tracking_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",order_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",items_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",tracking_invalid:"A tracking number isn't text, isn't 4 to 40 letters and digits (spaces, dashes and dots aside), or fails its carrier's format or check digit.",tracking_not_in_email:"A tracking number isn't in the e-mail, nor a miscopy of exactly one number in it.",tracking_is_order:"A tracking number is the order number: the e-mail labels it so, or the AI also gave it as an order number and its format doesn't name its carrier.",tracking_is_pickup_code:"The e-mail writes a tracking number only as a delivery or pickup code.",tracking_is_other_number:"The e-mail labels a tracking number as a phone, tax or bank number.",order_invalid:"An order number isn't text, has more than 60 characters, or doesn't have 3 to 40 letters and digits, at least one of them a digit.",order_not_in_email:"An order number isn't in the e-mail, nor a miscopy of exactly one number in it.",order_is_part:"An order number is only part of longer, hyphen- or slash-joined numbers, and not exactly one of them can be an order number.",order_is_tracking:"A tracking number whose format names its carrier was also given as an order number, which the e-mail calls it.",order_is_pickup_code:"The e-mail writes an order number only as a delivery or pickup code.",pickup_code_invalid:"The pickup code isn't text, has more than 20 characters, or isn't 3 or more letters and digits, spaces and hyphens aside.",pickup_code_not_in_email:"The pickup code isn't in the e-mail.",pickup_code_is_number:"The pickup code equals a tracking or order number.",pickup_point_invalid:"The pickup point isn't plain text, or has more than 120 characters.",merchant_invalid:"The merchant isn't plain text, or has more than 60 characters.",item_invalid:"An item isn't plain text.",carrier_unknown:"The carrier isn't text, or isn't a carrier Parcels knows.",carrier_not_in_email:"The carrier didn't send the e-mail, and the e-mail neither names it nor has a number whose format identifies it as that carrier's.",eta_start_unparsed:"A date can't be read.",eta_end_unparsed:"A date can't be read.",eta_start_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_before_start:"The last delivery day is before the first.",eta_not_delivery_date:"The date overlaps no delivery date in the e-mail, and it had passed when the e-mail arrived or the e-mail gives it as another date: a deadline, or an order, shipping, offer or replaced date.",eta_not_in_text:"The e-mail has no date, weekday or span at all. A delivery today, in an out-for-delivery e-mail, is allowed.",eta_is_mail_day:"In an order or shipping e-mail, the date is the day the e-mail arrived, and no delivery phrase in its subject or text gives that day, nor a sentence saying the customer receives the parcel that day.",window_start_unparsed:"A time can't be read.",window_end_unparsed:"A time can't be read.",window_end_before_start:"The time window doesn't end after it starts.",window_without_date:"A time window comes without a date.",not_parcel_has_tracking:"The answer says the e-mail isn't about a parcel, but gives a tracking number, or the e-mail has one whose format identifies it."},Yr={tracking_added_by_detector:"Parcels' own detector added a tracking number that the e-mail writes.",pickup_code_from_text:"The e-mail's only delivery or pickup code was used, as the answer gave none that the e-mail writes.",item_recommended:"Products the e-mail lists only under Buy again or Recommended for you were dropped.",item_is_number:"An item that was the parcel's tracking or order number, code or reference was dropped.",item_is_carrier_label:"In a carrier's e-mail, an item that only names the sender, the carrier or the shipper was dropped, such as Envios Exemplo in your Envios Exemplo package.",item_placeholder:"A generic placeholder given as an item, such as Item 1, was dropped.",item_fragment:"Pieces of a promotion or a footer given as items, such as Recomende or e ganhe, were dropped.",kind_from_text:"The e-mail's words give a different status from the answer's, and theirs was used.",out_for_delivery_not_today:"Out for delivery, with a later delivery date and no such words in the e-mail, was read as in transit.",eta_dropped_for_kind:"A date was dropped, as no delivery is pending in e-mails of this kind.",eta_from_text:"The date by the e-mail's delivery words was used, as the answer gave another date or none.",order_moved_to_tracking:"An order number was the parcel's tracking number: in a carrier's e-mail, or given as both, as a number whose format names its carrier, while the e-mail doesn't call it an order.",order_from_text:"An order number was taken as the e-mail writes it: the whole joined number, or a miscopy repaired.",tracking_from_text:"A miscopied tracking number was replaced by the e-mail's own.",merchant_is_carrier:"The shop given was this e-mail's carrier, so it was dropped.",carrier_unproven:"The shop, such as Amazon, was given as the carrier without proof that it delivers, so the carrier was left empty.",merchant_from_sender_name:"A shop given as a domain was named from the sender's name.",merchant_from_text:"A shop given as a domain was named from a line of the e-mail.",pickup_point_not_pickup:"An address the e-mail doesn't give as a pickup point was dropped.",pickup_point_generic:"A generic pickup point, such as a branch, was dropped."},Qr={same_number:"same tracking number",same_merchant_eta:"same shop and delivery date",same_merchant_day:"same shop, delivered on the expected day",same_merchant_domain:"the shop's tracked shipment followed its order",same_order:"same order",same_reference:"same shipment reference",amazon_tracking:"Amazon's tracking matches the carrier's times",parcel_switch:"the Parcel app switched Amazon's tracking to the carrier's number",relay:"the shop relayed the carrier's news"};function p(t,e){return t.replace(/\{(\w+)\}/g,(n,r)=>Object.hasOwn(e,r)?String(e[r]):n)}var Bo=/^Validation error:\s*/;function Zr(t){return t.replace(Bo,"").trim()||t.trim()}function re(t){if(typeof t=="string"&&t.trim())return Zr(t);if(t&&typeof t=="object"){let e=t.message;if(typeof e=="string"&&e.trim())return Zr(e);let n=t.code;if(typeof n=="string"&&n.trim())return n}return s.unknownError}var Wo=["a[href]","button:not([disabled])","input:not([disabled]):not([type='hidden'])","select:not([disabled])","textarea:not([disabled])","[tabindex]:not([tabindex='-1'])"].join(",");function jo(t){return[...t.querySelectorAll(Wo)].filter(e=>!e.closest("[hidden], [inert]")&&e.getClientRects().length>0)}function Xr(t,e){if(t.key!=="Tab"||t.altKey||t.ctrlKey||t.metaKey)return;let n=jo(e),r=n[0],i=n[n.length-1];if(!r||!i){t.preventDefault(),e.focus();return}let a=e.getRootNode().activeElement,d=a instanceof HTMLElement&&e.contains(a)&&a!==e;t.shiftKey&&(!d||a===r)?(t.preventDefault(),i.focus()):!t.shiftKey&&(!d||a===i)&&(t.preventDefault(),r.focus())}var Ko="parcels-error",Jr="parcels-open-parcel",ei="parcels-open-return",de=class extends ae{static properties={hass:{attribute:!1},_open:{state:!0},_busy:{state:!0},_error:{state:!0}};_returnFocus=null;_pressedBackdrop=!1;_hadFocus=!1;_session=0;constructor(){super(),this.hass=void 0,this._open=!1,this._busy=!1,this._error=null}render(){return l`<dialog
      aria-labelledby="dialog-title"
      @close=${this._onClose}
      @keydown=${this._onKeyDown}
      @pointerdown=${this._onPointerDown}
      @click=${this._onClick}
    >
      ${this._open?this.renderContent():c}
    </dialog>`}renderContent(){return c}canLightDismiss(){return!this._busy}dialogClosed(){}handleEscape(){return!1}get isOpen(){return this._open}async showDialog(e){this._session+=1,this._returnFocus=e,this._open=!0,this._busy=!1,this._error=null,await this.updateComplete;let n=this._dialog();!n||!this._open||!this.isConnected||(n.open||n.showModal(),this.focusInDialog("[data-autofocus]"))}closeDialog(){let e=this._dialog();e?.open&&e.close(),this._finishClose(!0)}focusInDialog(e){this.renderRoot.querySelector(`dialog ${e}`)?.focus()}async focusAfterRender(e){await this.updateComplete,this._open&&this.focusInDialog(e)}async runAction(e,n,r){if(this._busy)return;let i=this._session;this._busy=!0,this._error=null;try{await e(),this._open&&this._session===i&&n?.()}catch(o){let a=p(s.actionFailed,{message:re(o)});this._open&&this._session===i?r?r(a):this._error=a:this.dispatchEvent(new CustomEvent(Ko,{detail:a}))}finally{this._session===i&&(this._busy=!1)}}disconnectedCallback(){super.disconnectedCallback(),this._finishClose(!1)}willUpdate(e){this._hadFocus=this._open&&!!this.shadowRoot?.activeElement}updated(e){this._hadFocus&&this._open&&!this.shadowRoot?.activeElement&&this.focusInDialog("[data-autofocus]"),this._hadFocus=!1}_dialog(){return this.renderRoot.querySelector("dialog")}_finishClose(e){if(!this._open)return;let n=this._returnFocus;this._returnFocus=null,this._open=!1,this._busy=!1,this._error=null,this._pressedBackdrop=!1,this.dialogClosed(),e&&n?.()}_onClose(e){let n=e.currentTarget;e.target===n&&!n.open&&this._finishClose(!0)}_onKeyDown(e){if(e.key==="Escape"&&this.handleEscape()){e.preventDefault(),e.stopPropagation();return}Xr(e,e.currentTarget)}_onPointerDown(e){this._pressedBackdrop=e.target===e.currentTarget}_onClick(e){let n=this._pressedBackdrop&&e.target===e.currentTarget;this._pressedBackdrop=!1,n&&this.canLightDismiss()&&this.closeDialog()}};var Go=/^(\d{4})-(\d{2})-(\d{2})$/,qo=/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)(?:[.,](\d+))?(Z|[+-]\d{2}(?::?\d{2})?)?$/i,Vo=[31,28,31,30,31,30,31,31,30,31,30,31];function Yo(t){return t%4===0&&t%100!==0||t%400===0}function Qo(t,e){return e===2&&Yo(t)?29:Vo[e-1]??0}function Ot(t){if(typeof t!="string")return null;let e=Go.exec(t);if(!e)return null;let n=Number(e[1]),r=Number(e[2]),i=Number(e[3]);return r<1||r>12||i<1||i>Qo(n,r)?null:{year:n,month:r,day:i}}function K(t){return Ot(t)!==null}function Pt(t){let e=Ot(t);if(!e)throw new RangeError(`Not a YYYY-MM-DD date: ${t}`);return e}function Lt({year:t,month:e,day:n}){let r=e<=2?t-1:t,i=Math.floor(r/400),o=r-i*400,a=(e+9)%12,d=Math.floor((153*a+2)/5)+n-1,u=o*365+Math.floor(o/4)-Math.floor(o/100)+d;return i*146097+u-719468}function Zo(t){let e=t+719468,n=Math.floor(e/146097),r=e-n*146097,i=Math.floor((r-Math.floor(r/1460)+Math.floor(r/36524)-Math.floor(r/146096))/365),o=r-(365*i+Math.floor(i/4)-Math.floor(i/100)),a=Math.floor((5*o+2)/153),d=o-Math.floor((153*a+2)/5)+1,u=a<10?a+3:a-9;return{year:i+n*400+(u<=2?1:0),month:u,day:d}}function Xo({year:t,month:e,day:n}){return`${String(t).padStart(4,"0")}-${String(e).padStart(2,"0")}-${String(n).padStart(2,"0")}`}function J(t,e){return Xo(Zo(Lt(Pt(t))+e))}function G(t,e){return Lt(Pt(e))-Lt(Pt(t))}function Jo(t){return((Lt(Pt(t))+3)%7+7)%7}function me(t){return J(t,-Jo(t))}function ni(t){return Array.from({length:7},(e,n)=>J(t,n))}function v(t,e){return t<e?-1:t>e?1:0}function ri(t,e){return v(t,e)>=0?t:e}function C(t){if(typeof t!="string")return null;let e=qo.exec(t.trim());if(!e)return null;let[,n,r,i,o]=e;if(!n||!r||!K(n))return null;let a=i?`.${i.slice(0,3).padEnd(3,"0")}`:"",d="Z";if(o&&o.toUpperCase()!=="Z"){let h=o.slice(1).replace(":","").padEnd(4,"0");d=`${o[0]}${h.slice(0,2)}:${h.slice(2,4)}`}let u=Date.parse(`${n}T${r}${a}${d}`);return Number.isNaN(u)?null:u}var ti=new Map;function ea(t){let e=ti.get(t);if(!e){let n={calendar:"gregory",numberingSystem:"latn",year:"numeric",month:"2-digit",day:"2-digit"};try{e=new Intl.DateTimeFormat("en-US",{...n,timeZone:t})}catch{e=new Intl.DateTimeFormat("en-US",{...n,timeZone:"UTC"})}ti.set(t,e)}return e}function I(t,e){if(K(t))return t;let n=C(t);if(n===null)return null;let r="",i="",o="";for(let d of ea(e).formatToParts(n))d.type==="year"?r=d.value:d.type==="month"?i=d.value:d.type==="day"&&(o=d.value);let a=`${r.padStart(4,"0")}-${i}-${o}`;return K(a)?a:null}function ta(t){return[...new Set(t)]}function ii(t){return ta(t.split(/[\n,;]+/).map(e=>e.trim()).filter(Boolean))}function na(t){return t.split(/\r?\n/).map(e=>e.trim()).filter(Boolean)}var ra=/[\s\-.\u00ad\u200b-\u200d\u2010-\u2015\u2060\u2212\ufeff]/g,ia=/^[0-9A-Za-z]{9}_\d{1,2}$/;function si(t){let e=t.replace(ra,"");return e?ia.test(e)||/^[0-9A-Za-z]{5,40}$/.test(e)&&/\d/.test(e)?null:s.trackingInvalid:s.trackingRequired}function ce(t){let e=/^(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?$/.exec((t??"").trim());if(!e)return null;let n=Number(e[1]),r=Number(e[2]);return n>23||r>59?null:`${String(n).padStart(2,"0")}:${String(r).padStart(2,"0")}`}function ie(t){let e=t.trim();return e||null}function sa(t,e){return e&&!t?s.dateEndWithoutStart:t&&e&&v(e,t)<0?s.dateEndBeforeStart:null}function oa(t,e){let n=ce(t),r=ce(e);return n&&r&&r<=n?s.windowEndBeforeStart:null}function oi(t){return{eta_start:t.eta_start??"",eta_end:t.eta_end??"",window_start:ce(t.window_start)??"",window_end:ce(t.window_end)??""}}function It(t){let e=sa(t.eta_start,t.eta_end);if(e)return{message:e,field:e===s.dateEndWithoutStart?"eta_start":"eta_end"};let n=oa(t.window_start,t.window_end);return n?{message:n,field:"window_end"}:null}function ai(t,e){return{parcel_id:t,eta_start:ie(e.eta_start),eta_end:ie(e.eta_end),window_start:ce(e.window_start),window_end:ce(e.window_end)}}var li="shipped";function Tn(t){return{kind:t?.kind||li,merchant:t?.merchant??"",carrier:t?.carrier??"",tracking_numbers:(t?.tracking_numbers??[]).join(", "),order_numbers:(t?.order_numbers??[]).join(", "),eta_start:t?.eta_start??"",eta_end:t?.eta_end??"",window_start:ce(t?.window_start)??"",window_end:ce(t?.window_end)??"",pickup_point:t?.pickup_point??"",pickup_code:t?.pickup_code??"",items:(t?.items??[]).join(`
`),reference:t?.reference??""}}function di(t){return{kind:t.kind.trim()||li,merchant:ie(t.merchant),carrier:ie(t.carrier),tracking_numbers:ii(t.tracking_numbers),order_numbers:ii(t.order_numbers),eta_start:ie(t.eta_start),eta_end:ie(t.eta_end),window_start:ce(t.window_start),window_end:ce(t.window_end),pickup_point:ie(t.pickup_point),pickup_code:ie(t.pickup_code),items:na(t.items),reference:ie(t.reference)}}function ci(t){let e=t.tracking_number.trim();if(!e)return null;let n={tracking_number:e},r=ie(t.carrier);r&&(n.carrier=r);let i=ie(t.merchant);return i&&(n.merchant=i),t.private&&(n.private=!0),n}function Rn(t,e){return t.length>0&&t.length<e}var aa="https://github.com/fratei/ha-parcels";function F(t,e){customElements.get(t)||customElements.define(t,e)}function ve(t,e,n){let r=window;Array.isArray(r.customCards)||(r.customCards=[]);let i=r.customCards;i.some(o=>o?.type===t)||i.push({type:t,name:e,description:n,preview:!0,documentationURL:aa})}var H=R`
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
`,Ke=R`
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
  .chip-title.unknown,
  .chip-items.unknown {
    color: var(--secondary-text-color, #727272);
    font-style: italic;
    font-weight: 400;
  }
  .chip-items.possibly {
    font-style: italic;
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
`,Nt=R`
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
`,ye=R`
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
`;var ui={tracking_number:"",carrier:"",merchant:"",private:!1},An=class extends de{static properties={_form:{state:!0},_missingNumber:{state:!0}};static styles=[H,ye,R`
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
    `];constructor(){super(),this._form=ui,this._missingNumber=!1}async open(e=null){this._form=ui,this._missingNumber=!1,await this.showDialog(e)}canLightDismiss(){return!1}renderContent(){let e=this._form,n=this._missingNumber;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${s.addTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${s.close}
          title=${s.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <form id="add-form" novalidate @submit=${this._submit}>
          <label class="field">
            <span class="field-label">${s.fieldTrackingNumber}</span>
            <input
              id="tracking-number"
              name="tracking_number"
              required
              autocomplete="off"
              autocapitalize="characters"
              spellcheck="false"
              data-autofocus
              .value=${D(e.tracking_number)}
              aria-invalid=${n?"true":"false"}
              aria-describedby=${n?"tracking-error":c}
              @input=${this._onInput}
            />
          </label>
          ${n?l`<p class="field-error" id="tracking-error">${s.trackingRequired}</p>`:c}
          <label class="field">
            <span class="field-label">${s.fieldCarrier}</span>
            <select name="carrier" @change=${this._onInput}>
              <option value="" ?selected=${e.carrier===""}>${s.carrierAuto}</option>
              ${Et().map(r=>l`<option value=${r.id} ?selected=${e.carrier===r.id}>
                    ${r.name}
                  </option>`)}
            </select>
          </label>
          <label class="field">
            <span class="field-label">${s.fieldMerchant}</span>
            <input
              name="merchant"
              autocomplete="off"
              .value=${D(e.merchant)}
              @input=${this._onInput}
            />
          </label>
          <label class="check-row">
            <input
              type="checkbox"
              name="private"
              .checked=${D(e.private)}
              @change=${this._onInput}
            />
            <span>${s.fieldPrivate}</span>
          </label>
        </form>
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${s.cancel}</button>
        <button
          type="submit"
          form="add-form"
          class="btn primary"
          aria-disabled=${this._busy?"true":"false"}
        >
          ${s.addSubmit}
        </button>
      </div>
    `}_onInput(e){let n=e.currentTarget,r=n.name,i=n instanceof HTMLInputElement&&n.type==="checkbox"?n.checked:n.value;this._form={...this._form,[r]:i},r==="tracking_number"&&this._missingNumber&&n.value.trim()&&(this._missingNumber=!1)}_submit(e){e.preventDefault();let n=this.hass;if(!n||this._busy)return;let r=ci(this._form);if(!r){this._missingNumber=!0,this.focusAfterRender("#tracking-number");return}this.runAction(()=>X(n,"add",r),()=>this.closeDialog())}};F("parcels-add-dialog",An);function En(t){return typeof t=="string"&&t!==""?t:null}function la(t){let e=typeof t=="object"&&t!==null?t:{},n=En(e.path),r=e.item_names===!0;return n?{path:n,url:En(e.url),created:En(e.created),item_names:r}:{path:null,url:null,created:null,item_names:r}}function da(t,e){return t.path?t.url??`${e.replace(/\/+$/,"")}${t.path}`:null}var Cn=class extends de{static properties={_feed:{state:!0},_asking:{state:!0},_copyState:{state:!0},_status:{state:!0}};static styles=[H,ye,R`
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
    `];constructor(){super(),this._feed=null,this._asking=null,this._copyState="idle",this._status=""}async open(e=null){this._reset(),await this.showDialog(e),await this._command("calendar_feed","[data-autofocus]")}dialogClosed(){this._reset()}_reset(){this._feed=null,this._asking=null,this._copyState="idle",this._status=""}_command(e,n,r=""){let i=this.hass;if(!i)return Promise.resolve();let o=null;return this.runAction(async()=>{o=await j(i,e)},()=>{this._feed=la(o),this._asking=null,this._copyState="idle",this._status=r,this.focusAfterRender(n)})}renderContent(){let e=this._feed;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${s.feedTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${s.close}
          title=${s.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p>${s.feedIntro}</p>
        <p class="hint">${s.feedWhat}</p>
        ${e?this._renderItemNames(e):c}
        ${e===null?this._error?c:l`<p class="hint" role="status">${s.feedLoading}</p>`:e.path?this._renderLink(e):l`<p class="hint">${s.feedPrivacy}</p>`}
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
          <span class="grow">${s.feedItemsOn}</span>
        </div>`:l`<p class="hint" data-item-names>${s.feedItemsOff}</p>`}_renderLink(e){let n=typeof location>"u"?"":location.origin,r=da(e,n)??"";return l`
      <label class="field-label link-label" for="feed-link">${s.feedLink}</label>
      <div class="copy-row">
        <input
          id="feed-link"
          readonly
          spellcheck="false"
          .value=${r}
          @focus=${i=>i.currentTarget.select()}
        />
        <button type="button" class="btn primary" data-copy data-autofocus @click=${this._copy}>
          <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${s.feedCopy}
        </button>
        <span class="copy-status hint" role="status">
          ${this._copyState==="copied"?s.feedCopied:this._copyState==="failed"?s.feedCopyFailed:""}
        </span>
      </div>
      ${e.url?c:l`<div class="alert warning">
              <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${s.feedNoUrl}</span>
            </div>`}
      <p class="hint">${s.feedPrivacy}</p>
      <h3 class="section-title">${s.feedHowTitle}</h3>
      <ul class="how">
        <li>${s.feedHowApple}</li>
        <li>${s.feedHowGoogle}</li>
        <li>${s.feedHowOutlook}</li>
      </ul>
      <p class="hint">${s.feedReach}</p>
    `}_renderAsking(e){let n=e==="reset";return l`<div class="dialog-status">
      <div class="alert warning" role="group" aria-labelledby="feed-ask">
        <span class="grow" id="feed-ask"
          >${n?s.feedResetAsk:s.feedDeleteAsk}</span
        >
        <button type="button" class="btn" data-ask-cancel @click=${this._cancelAsking}>
          ${s.cancel}
        </button>
        <button
          type="button"
          class=${n?"btn primary":"btn danger primary"}
          data-ask-confirm
          aria-disabled=${this._busy?"true":"false"}
          @click=${n?this._resetLink:this._deleteLink}
        >
          ${n?s.feedReset:s.feedDelete}
        </button>
      </div>
    </div>`}_renderActions(e){let n=this._busy?"true":"false";return e?.path?l`<button
          type="button"
          class="btn danger"
          data-ask="delete"
          aria-disabled=${n}
          @click=${()=>this._ask("delete")}
        >
          ${s.feedDelete}
        </button>
        <button
          type="button"
          class="btn"
          data-ask="reset"
          aria-disabled=${n}
          @click=${()=>this._ask("reset")}
        >
          ${s.feedReset}
        </button>
        <span class="spacer"></span>
        <button type="button" class="btn" @click=${this.closeDialog}>${s.close}</button>`:l`<button type="button" class="btn" @click=${this.closeDialog}>
        ${s.close}
      </button>
      ${e?l`<button
              type="button"
              class="btn primary"
              data-create
              data-autofocus
              aria-disabled=${n}
              @click=${this._createLink}
            >
              ${s.feedCreate}
            </button>`:c}`}_ask(e){this._busy||(this._asking=e,this._status="",this.focusAfterRender("[data-ask-cancel]"))}handleEscape(){return this._asking===null?!1:(this._cancelAsking(),!0)}_cancelAsking(){let e=this._asking;this._asking=null,e&&this.focusAfterRender(`[data-ask="${e}"]`)}_createLink(){this._command("calendar_feed/create","[data-copy]")}_resetLink(){this._command("calendar_feed/reset","[data-copy]",s.feedResetDone)}_deleteLink(){this._command("calendar_feed/delete","[data-create]",s.feedDeleteDone)}async _copy(e){let n=e.currentTarget,r=this.renderRoot.querySelector("#feed-link"),i=r?.value;if(!i)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(i),this._copyState="copied";return}catch{}r.focus(),r.select();let o=!1;try{o=document.execCommand("copy")}catch{o=!1}this._copyState=o?"copied":"failed",o&&n.focus()}};F("parcels-feed-dialog",Cn);function ca(t){try{return Intl.DateTimeFormat.supportedLocalesOf([t]),t}catch{return"en"}}function ua(){let t=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return t==="h11"||t==="h12"}function Ge(t,e){let n=ca(t?.locale?.language||t?.language||"en"),r=t?.locale?.time_format,i;r==="12"?i=!0:r==="24"?i=!1:r==="system"&&(i=ua());let o=t?.locale?.time_zone==="local"?void 0:e||t?.config?.time_zone||void 0;return{language:n,hour12:i,timeZone:o}}var pi=new Map;function ee(t,e,n){let r=e.hour!==void 0||e.timeStyle!==void 0,i={...e,timeZone:n?"UTC":t.timeZone};r&&t.hour12!==void 0&&(i.hour12=t.hour12);let o=JSON.stringify([t.language,i]),a=pi.get(o);if(!a){try{a=new Intl.DateTimeFormat(t.language,i)}catch{a=new Intl.DateTimeFormat(t.language,{...i,timeZone:void 0})}pi.set(o,a)}return a}function Dt(t){let e=Ot(t);return e?new Date(Date.UTC(e.year,e.month-1,e.day)):null}var Ft={weekday:"short",day:"numeric",month:"short"},hi={day:"numeric",month:"short",year:"numeric"},we={dateStyle:"medium"};function T(t,e,n=Ft){let r=Dt(t);return r?ee(e,n,!0).format(r):t}var pa={weekday:"short",day:"numeric"},ha=/^en(?:-|$)/;function mi(t,e){let n=Dt(t);if(!n)return t;let r=ee(e,pa,!0);if(ha.test(r.resolvedOptions().locale)){let i=r.formatToParts(n),o=i.find(d=>d.type==="weekday")?.value,a=i.find(d=>d.type==="day")?.value;if(o&&a)return`${o} ${a}`}return r.format(n)}function P(t,e,n,r=Ft){let i=Dt(t),o=Dt(e);return!i||!o?[t,e].filter(Boolean).join(" \u2013 "):t===e?ee(n,r,!0).format(i):ee(n,r,!0).formatRange(i,o)}function Mt(t,e){let n=/^(\d{1,2}):(\d{2})/.exec(t);if(!n)return t;let r=new Date(Date.UTC(1970,0,1,Number(n[1]),Number(n[2])));return ee(e,{hour:"numeric",minute:"2-digit"},!0).format(r)}function q(t,e,n){return t&&e?`${Mt(t,n)}\u2013${Mt(e,n)}`:t?p(s.windowFrom,{time:Mt(t,n)}):e?p(s.windowUntil,{time:Mt(e,n)}):null}function N(t,e){if(!t)return"";let n=C(t);return n===null?t:ee(e,{dateStyle:"medium",timeStyle:"short"},!1).format(n)}function fi(t,e,n){let r=C(t),i=C(e);return r===null||i===null||r===i?N(r===null?e:t,n):ee(n,{dateStyle:"medium",timeStyle:"short"},!1).formatRange(Math.min(r,i),Math.max(r,i))}var ma={year:"numeric",month:"2-digit",day:"2-digit"};function gi(t,e){let n=C(t);return n===null?"":ee(e,ma,!1).format(n)}var fa={hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"};function ga(t,e){return t%1e3!==0?!1:ee({language:"en-GB",hour12:void 0,timeZone:e},fa,!1).formatToParts(t).every(r=>r.type==="literal"||r.value==="00")}function se(t,e){let n=t?C(t):null;if(n===null)return"";let r=ee(e,Ft,!1).format(n);return ga(n,e.timeZone)?r:p(s.dayAtTime,{day:r,time:ee(e,{timeStyle:"short"},!1).format(n)})}function Z(t,e,n=Ft){let r=t?C(t):null;return r===null?"":p(s.dayTimeNotKnown,{day:ee(e,n,!1).format(r)})}function ke(t){if(typeof t!="string")return null;let e=t.trim();return e||null}function _i(t){let e=t.trim();if(!/^[a-z0-9]+(?:[_-][a-z0-9]+)*$/.test(e))return e;let n=e.replace(/[_-]+/g," ");return n.charAt(0).toUpperCase()+n.slice(1)}function qe(t,e){let n=ke(e);return n?Object.hasOwn(t,n)?t[n]??n:_i(n):""}function A(t){let e=ke(t.carrier_name);if(e)return e;let n=ke(t.carrier);return!n||n==="other"?null:Object.hasOwn(he,n)?Br(n):_i(n)}function k(t){return t.restricted?s.privateParcel:ke(t.merchant)??ke(t.name)??A(t)??ke(t.tracking_number)??s.unnamedParcel}function bi(t){let e=ke(t.name);return e&&!t.restricted&&e!==k(t)?e:null}function vi(t){return t.eta_source==="parcelapp"?$e(t.eta_source):null}function V(t){return qe(Wr,t)}function ct(t){return qe(Ct,t)}function $e(t){return qe(Kr,t)}function yi(t){return qe(Gr,t)}function wi(t){switch(t.inferred_reason){case"quiet":return s.inferredQuietNotice;case"return":return s.inferredReturnNotice;case"shipment":return s.inferredShipmentNotice;default:return s.inferredNotice}}function ki(t){return qe(qr,t)}function Pn(t,e){let n=ke(e);return n&&Object.hasOwn(t,n)?t[n]??null:null}function $i(t){return Pn(Yr,t)}function xi(t){return Pn(Vr,t)}function Si(t){return Pn(jr,t)}function Ht(t){return qe(Qr,t)}var xe={weekday:"short",day:"numeric",month:"short",year:"numeric"};function Ti(t,e){let n=V(t.status),r=t.status==="attempted"&&t.status_reported?s.reportedDate:s.sinceDate;if(t.status_undated){let i=t.status_timeless?Z(t.status_time,e,we):"";return`${n} \xB7 ${i?p(r,{date:i}):s.dateNotKnownInline}`}return t.status_time?`${n} \xB7 ${p(r,{date:N(t.status_time,e)})}`:n}function Ri(t,e){let n;if(t.delivered_undated)n=t.delivered_timeless&&Z(t.delivered_at,e,we)||s.dateNotKnown;else if(t.delivered_at)n=N(t.delivered_at,e);else return null;let r=Si(t.left_at);return r?`${n} \xB7 ${r}`:n}function Ai(t,e,n){let r=t.next_attempt;return r&&r>=e?T(r,n,xe):null}function Ei(t,e){return t.collect_by?T(t.collect_by,e,xe):null}var Ci=["doorbell","camera","sensor"],Pi=["neighbour","mailbox","door","reception","garage","locker"],Ut=["window_missed","late","stuck","delayed"];function Ln(t,e){let n=[],r=new Map;for(let i of t){let o=e(i),a=o===null?void 0:r.get(o);if(a){a.push(i);continue}let d=[i];n.push(d),o!==null&&r.set(o,d)}return n}function On(t,...e){return t.restricted||t.shipment_group===null?null:JSON.stringify([t.shipment_group,t.status,...e])}function Ve(t,e){return t.id<e.id?-1:t.id>e.id?1:0}function zt(t){return Ln(t,e=>On(e)).map(e=>{let n=[...e].sort(Ve);return{parcel:e.reduce((r,i)=>Ve(i,r)<0?i:r),members:n}})}function _a(t){return t.reduce((e,n)=>n!==null&&(e===null||n<e)?n:e,null)}function ba(t){return t.reduce((e,n)=>n!==null&&(e===null||n>e)?n:e,null)}function va(t){let e=i=>Ut.indexOf(i.reason),n=new Set,r=[];for(let i of t.flatMap(o=>o.attention).sort((o,a)=>e(o)-e(a)))n.has(i.reason)||(n.add(i.reason),r.push(i));return r}function Li(t,e){return e.length<2?t:{...t,window_start:_a(e.map(n=>n.window_start)),window_end:ba(e.map(n=>n.window_end)),ai:e.some(n=>n.ai),ai_filled:e.some(n=>n.ai_filled),private:e.some(n=>n.private),has_code:e.some(n=>n.has_code),pickup_code:ya(e),items:wa(t,e),auto_merged:e.find(n=>n.auto_merged)?.auto_merged??null,inferred:e.some(n=>n.inferred),awaiting_number:e.some(n=>n.awaiting_number),attention:va(e)}}function ya(t){let e=new Set;for(let n of t){let r=n.pickup_code?.trim();r&&e.add(r)}return e.size>0?[...e].join(", "):null}function wa(t,e){let n=[...t.items],r=new Set(n);for(let i of e)for(let o of i.items)r.has(o)||(r.add(o),n.push(o));return n}function Oi(t,e){let n=e.shipment_group;if(n===null||e.restricted)return[];let r=t.filter(i=>i.shipment_group===n&&!i.restricted).sort((i,o)=>(i.tracking_number??"").localeCompare(o.tracking_number??"","en",{numeric:!0})||Ve(i,o));return r.length>1?r:[]}var Bt="var(--secondary-text-color, #727272)",Ii="var(--info-color, #039be5)",ka="var(--warning-color, #ffa600)",$a="var(--success-color, #43a047)",Ni="var(--error-color, #db4437)",xa="var(--purple-color, #926bc7)",Mi={ordered:Bt,shipped:Ii,in_transit:Ii,out_for_delivery:ka,delivered:$a,attempted:Ni,exception:Ni,ready_for_pickup:xa,returned:Bt,cancelled:Bt},Di={ordered:"mdi:cart-outline",shipped:"mdi:truck-fast",in_transit:"mdi:truck-fast",out_for_delivery:"mdi:truck-delivery",delivered:"mdi:package-check",ready_for_pickup:"mdi:storefront",attempted:"mdi:alert-circle-outline",exception:"mdi:alert-circle-outline"};function Fi(t){return(Object.hasOwn(Di,t)?Di[t]:void 0)??"mdi:package-variant-closed"}function Ye(t){return Object.hasOwn(Mi,t)?Mi[t]:Bt}var Sa=new Set(["delivered","returned","cancelled"]);function He(t){return!Sa.has(t)}function M(t){let e=K(t.eta_start)?t.eta_start:null,n=K(t.eta_end)?t.eta_end:null,r=e??n;return r?{start:r,end:n&&v(n,r)>=0?n:r}:null}function te(t){return He(t.status)}function Wt(t,e){let n=C(t.status_time),r=C(e.status_time);return n!==r?n===null?1:r===null?-1:r-n:t.id<e.id?-1:t.id>e.id?1:0}function Ta(t){return(t.status==="attempted"||t.status==="exception")&&C(t.status_time)!==null}function Bi(t){return t.filter(e=>te(e)&&!e.archived&&M(e)===null&&!Ta(e)).sort(Wt)}var Ra=7,Aa=9999;function Hi(t){return t.replace(/[^0-9a-z]/gi,"").toUpperCase()}function Ui(t){return t.merchant?.trim().toLowerCase()??""}function Wi(t,e){let n=t.delivered_undated&&!t.delivered_timeless;return t.status!=="delivered"||t.inferred||n?null:I(t.delivered_at,e)}function zi(t,e){let n=Wi(t,e);if(n)return{start:n,end:n};let r=M(t);if(r)return r;let i=I(t.delivered_at??t.status_time,e);return i?{start:i,end:i}:null}function ji(t,e,n){let r=(i,o)=>{let a=Wi(i,n),d=I(o.shipped_at??o.ordered_at,n);return a!==null&&d!==null&&v(a,d)<0};return r(t,e)||r(e,t)}function In(t,e,n){let r=zi(t,n),i=zi(e,n);return!r||!i?Aa:v(r.end,i.start)<0?G(r.end,i.start):v(i.end,r.start)<0?G(i.end,r.start):0}function Nn(t,{timeZone:e}){let n=new Set(t.order_numbers.map(Hi).filter(Boolean)),r=Ui(t),i=o=>o.order_numbers.some(a=>n.has(Hi(a)))?0:r&&Ui(o)===r?1:2;return(o,a)=>i(o)-i(a)||+!te(o)-+!te(a)||In(t,o,e)-In(t,a,e)||Wt(o,a)}function Ea(t,{today:e,timeZone:n}){if(t.archived||t.status==="cancelled")return!0;if(te(t))return!1;let r=I(t.delivered_at??t.status_time,n);return r!==null&&G(r,e)>Ra}function Ki(t,e,n,r=new Set){let i=[],o=[];for(let d of t){if(d.id===e.id||d.restricted)continue;(Ea(d,n)||ji(e,d,n.timeZone)?o:i).push(d)}i.sort(Nn(e,n)),o.sort(Wt);let a=(d,u)=>Number(r.has(d.id))-Number(r.has(u.id));return{likely:i.sort(a),older:o.sort(a)}}function Gi(t,e,n){return e.has(t)?"ruled_out":n.has(t)?"elsewhere":null}function qi(t,e){let n=e.toLowerCase().split(/\s+/).filter(Boolean);return n.length?t.filter(r=>{let i=[r.merchant,A(r),r.tracking_number,...r.order_numbers,...r.items].filter(Boolean).join(" ").toLowerCase();return n.every(o=>i.includes(o))}):[...t]}function Vi(t){let e=new Map;for(let n of t??[]){let r=e.get(n.parcel.id)??[];for(let i of n.candidates)r.some(o=>o.id===i.id)||r.push(i);e.set(n.parcel.id,r)}return e}function Mn(t,e){let n=[],r=new Set,i=(o,a,d)=>{r.has(a.id)||(r.add(a.id),n.push({suggestionId:o.id,parcel:a,candidateId:d,reason:o.reason}))};for(let o of t??[])if(o.parcel.id===e)for(let a of o.candidates)i(o,a,a.id);else o.candidates.some(a=>a.id===e)&&i(o,o.parcel,e);return n}function Yi(t,e,{timeZone:n}){let r=i=>In(t,i.parcel,n);return e.filter(i=>!ji(t,i.parcel,n)).sort((i,o)=>r(i)-r(o)||Wt(i.parcel,o.parcel))}function Qi(t,e,n){return Mn(t,e).map(r=>r.parcel).filter(r=>r.id!==n&&!r.archived&&!r.restricted&&r.status!=="cancelled"&&r.status!=="returned"&&(r.items.length>0||r.order_numbers.length>0))}function Ca(t){let e=t.length>1,n=t.some(r=>r.candidateId===r.parcel.id);return t.length&&t.every(r=>r.reason==="same_reference")?n?s.possibleHintShipment:e?s.possibleHintStemMany:s.possibleHintStemOne:t.length&&t.every(r=>r.reason==="amazon_tracking")?n?e?s.possibleHintAmazonDeliveryMany:s.possibleHintAmazonDeliveryOne:e?s.possibleHintAmazonMany:s.possibleHintAmazonOne:t.length&&t.every(r=>r.reason==="same_order")?e?s.possibleHintSameOrderMany:s.possibleHintSameOrderOne:n?e?s.possibleHintDeliveryMany:s.possibleHintDeliveryOne:e?s.possibleHintOrderMany:s.possibleHintOrderOne}var Pa=new Set(["same_reference","amazon_tracking","same_order"]);function Zi(t){let e=new Map;for(let n of t){let r=Pa.has(n.reason)?n.reason:"",i=e.get(r);i?i.push(n):e.set(r,[n])}return[...e.values()].map(n=>({hint:Ca(n),matches:n}))}function Ji(t,e,n){return e?.kind==="delivered"||e?.kind==="returned"||e?.kind==="late"?null:q(t.window_start,t.window_end,n)}var es={day:"numeric",month:"short"};function ts(t,e){return t?.kind!=="late"||!t.expected?null:G(t.expected,t.from)<=6?mi(t.expected,e):T(t.expected,e,es)}function La(t,e){let n=ts(t,e);return n&&p(t?.since?s.lateSince:s.lateExpected,{date:n})}function Oa(t,e){let n=ts(t,e);return n&&p(t?.since?s.lateSinceLabel:s.lateExpectedLabel,{date:n})}function ns(t,e,n,r){let i=r?Oa(e,n):La(e,n);if(i)return i;let o=t.attention[0];switch(o?.reason){case"window_missed":{let a=q(o.window_start,o.window_end,n);return a?p(r?s.windowMissedAtLabel:s.windowMissedAt,{window:a}):r?s.windowMissedLabel:s.windowMissed}case"late":{if(!o.expected)return s.lateGroup;let a=T(o.expected,n,es),d=o.since?r?s.lateSinceLabel:s.lateSince:r?s.lateExpectedLabel:s.lateExpected;return p(d,{date:a})}case"stuck":return zn(o.days);case"delayed":return s.delayed;default:return null}}function rs(t,e,n){return ns(t,e??null,n,!1)}function is(t){return!t.restricted&&A(t)===null}function ss(t){return t!==void 0&&t>1?p(s.packages,{count:String(t)}):null}function Hn(t){return t.restricted?null:ut(t.merchant)??ut(t.name)}function Qe(t){return t.restricted?s.privateParcel:Hn(t)??s.unknownSeller}function Un(t){if(t.restricted)return null;let e=ut(t.pickup_code);return e?p(s.pin,{code:e}):null}function os(t,e){let n=e.placement??null,r=[],i=A(t);if(i&&r.push(i),e.showStatus){let u=V(t.status);u&&r.push(u)}let o=ss(e.count);o&&r.push(o),e.showRange&&n&&n.from!==n.to&&r.push(P(n.from,n.to,e.locale));let a=Ji(t,n,e.locale);a&&r.push(a);let d=e.showEstimate?as(t):null;return d&&r.push(jt(d,e.locale)),is(t)&&r.push(s.carrierNotKnown),r.join(" \xB7 ")}function as(t){return t.restricted||M(t)!==null?null:t.estimate}var Ia=/^\d{1,3}\s*[x×]\s+/i,Na=/\s*(?:[,;(|[]|\s[-–—]\s)/,Xi=8;function ut(t){if(typeof t!="string")return null;let e=t.replace(/\s+/g," ").trim();return e||null}function ls(t){let e=t.replace(Ia,""),n=e.search(Na);return(n>0?e.slice(0,n):e).trim()||t}function ds(t){let e=ls(t).split(" ").slice(0,3);for(;e.length>1&&e.join(" ").length>24;)e.pop();return e.join(" ")}function Ma(t){let e=ls(t).split(" "),n=e[0]??t;return n.length<4&&e.length>1?`${n} ${e[1]}`:n}function Se(t){if(t.restricted)return null;let e=(t.items??[]).map(ut).filter(i=>i!==null);if(e.length===0)return null;if(e.length===1)return e[0]??null;let n=e.map(e.length===2?ds:Ma),r=n.slice(0,Xi);return n.length>Xi&&r.push("\u2026"),`${p(s.itemsCount,{count:String(e.length)})} \xB7 ${r.join(", ")}`}function cs(t){let e=(t.items??[]).map(ut).filter(i=>i!==null),n=e[0];if(t.restricted||n===void 0)return null;let r=ds(n);return e.length>1?p(s.itemsMore,{name:r,count:String(e.length-1)}):r}function us(t){let e=t.length===1?t[0]:void 0;if(e!==void 0){let r=Se(e);return r?p(s.possibly,{items:r}):null}let n=[...new Set(t.map(cs).filter(r=>r!==null))];return n.length?p(s.possibly,{items:n.join(s.possiblyOr)}):null}function ps(t,e){let{locale:n}=e,r=e.placement??null,i=ns(t,r,n,!0),o=i?[i,Qe(t)]:[Qe(t)],a=ss(e.count);a&&o.push(a);let d=A(t);d?o.push(p(s.carrierIs,{carrier:d})):is(t)&&o.push(s.carrierNotKnownLabel);let u=V(t.status),h=r?T(r.from,n):"";switch(r?.kind){case"delivered":o.push(p(s.deliveredOn,{date:h}));break;case"returned":o.push(p(s.returnedOn,{date:h}));break;case"pickup":o.push(p(s.readyForPickupSince,{date:h}));break;case"status":o.push(p(s.statusOn,{status:u,date:h}));break;case"late":u&&o.push(u);break;case"eta":u&&o.push(u),o.push(p(s.expectedOn,{date:P(r.from,r.to,n)}));break;default:{u&&o.push(u);let f=r?null:as(t);f&&o.push(p(s.estimatedOn,{date:P(f.start,f.end,n)}));break}}let g=Ji(t,r,n);g&&o.push(g);let m=Se(t);if(m?o.push(m):e.possibly&&!t.restricted&&o.push(e.possibly),!t.restricted){t.ai?o.push(s.aiBadgeLabel):t.ai_filled&&o.push(s.aiFilledLabel),t.auto_merged&&o.push(s.autoMergedLabel),t.inferred&&o.push(s.inferredLabel),t.awaiting_number&&o.push(s.awaitingNumberLabel);let f=Un(t);f?o.push(f):t.has_code&&o.push(s.hasCode)}return(t.private||t.restricted)&&o.push(s.privateLabel),e.continuesBefore&&o.push(s.continuesBefore),e.continuesAfter&&o.push(s.continuesAfter),o.join(", ")}function Ue(t){let e=t?.trim();if(!e)return null;if(e.length<=6)return e;let n=e.replace(/[^0-9a-z_]/gi,""),r="",i=0;for(let o=n.length-1;o>=0&&i<5;o-=1){let a=n.charAt(o);r=a+r,a!=="_"&&(i+=1)}return`\u2026${r.replace(/^_+/,"")}`}var Dn=3;function Da(t){let e=t.restricted?[]:t.senders??[];if(!e.length)return null;let n=e.slice(0,Dn).map(r=>{let i=r.source!=="email",o=r.count<=1,a=i?o?s.candidateUpdate:s.candidateUpdates:o?s.candidateEmail:s.candidateEmails;return p(a,{count:String(r.count),name:r.name})});return e.length>Dn&&n.push(p(s.candidateMore,{count:String(e.length-Dn)})),n.join(", ")}function Fa(t){let e=t.restricted?[]:t.senders??[],n=r=>r.source!=="email";return e.length&&e.every(n)?s.trackingNoItems:e.some(r=>r.carrier)&&e.every(r=>r.carrier||n(r))?s.carrierEmailsNoItems:s.itemsNotKnown}function Ha(t,e){let n=t.delivered_at??t.status_time,r=t.delivered_at?t.delivered_undated:t.status_undated,i=t.delivered_at?t.delivered_timeless:t.status_timeless;if(r)return i&&Z(n,e)||s.dateNotKnownInline;if(!t.inferred){let d=se(n,e);if(d)return d}let o=e.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,a=I(n,o);return a?P(a,a,e):null}function pt(t,e){let n=t.amazon_tracking;if(!n)return null;let r=n.timeless?Z(n.delivered,e):se(n.delivered,e);return r?n.place?p(s.amazonTrackingAt,{when:r,place:n.place}):p(s.amazonTracking,{when:r}):null}function Ze(t,e){let n=[V(t.status)];if(te(t)){let a=M(t);n.push(a?P(a.start,a.end,e):null,q(t.window_start,t.window_end,e))}else n.push(Ha(t,e));let r=[A(t)??s.carrierNotKnown],i=Ue(t.tracking_number);i&&r.push(p(s.numberTail,{tail:i}));let o=Ue(t.order_numbers[0]);return o&&r.push(p(s.orderTail,{tail:o})),{title:Qe(t),when:n.filter(Boolean).join(" \xB7 "),carrier:r.join(" \xB7 "),items:Se(t),emails:Da(t),noItems:Fa(t)}}function ht(t,e){let n=Ze(t,e);return[n.title,n.items,n.carrier,n.when].filter(Boolean).join(" \xB7 ")}var Fn=3;function hs(t){let e=t.slice(0,Fn).map(n=>{let r=cs(n)??Qe(n),i=Ue(n.order_numbers[0]);return i?p(s.couldAlsoBeOrder,{items:r,tail:i}):r});return e.length?(t.length>Fn&&e.push(p(s.candidateMore,{count:String(t.length-Fn)})),p(s.couldAlsoBe,{list:e.join("; ")})):null}var ms="var(--pink-color, #e91e63)",Xe="mdi:package-up",Ua={email:s.pickupRuleEmail,next_working_day:s.pickupRuleNextWorkingDay,assumed:s.pickupRuleAssumed};function fs(t){let e=t?.replace(/\s+/g," ").trim();return e||null}function Te(t,e){return t.received||t.picked_up!==null||v(t.day,e)<0}function gs(t,e){return!t.restricted&&t.pickup!==null&&!Te(t,e)}function _s(t,e){return!t.restricted&&t.picked_up!==null&&!t.received&&v(t.day,e)>=0}function oe(t){return t.restricted?s.privateReturn:fs(t.merchant)??s.unknownSeller}function Bn(t){return t?Ua[t]:null}function bs(t){return t.restricted?null:A(t)}function mt(t,e){return t.received?s.returnReceived:t.picked_up!==null?s.returnPickedUp:t.pickup===null?s.returnStarted:Te(t,e)?s.returnPickedUp:s.returnPickup}function vs(t,e){let n=mt(t,e),r=bs(t);return r?`${n} \xB7 ${r}`:n}function ys(t,e,n){let r=t.restricted?null:fs(t.merchant),i=[t.restricted?s.privateReturn:r?p(s.returnTo,{merchant:r}):s.returnPlain],o=T(t.day,e),a=t.picked_up===null?"":se(t.picked_up,e);if(a)i.push(p(s.pickedUpOn,{date:a}));else if(t.pickup===null)i.push(p(s.returnStartedOn,{date:o}));else if(Te(t,n))v(t.day,n)<=0&&i.push(p(s.pickedUpOn,{date:o}));else{i.push(p(s.pickupOn,{date:o}));let h=Bn(t.pickup_rule);h&&i.push(h)}t.received&&i.push(s.receivedByShopLabel);let d=bs(t);d&&i.push(p(s.carrierIs,{carrier:d}));let u=Se(t);return u&&i.push(u),(t.private||t.restricted)&&i.push(s.privateLabel),i.join(", ")}function ws(t,e){return t.filter(n=>n.parcel_ids.includes(e))}function fe(t,e){let n=I(t.status_time,e.timeZone);switch(t.status){case"cancelled":return null;case"delivered":{let o=I(t.delivered_at,e.timeZone)??n;return o?{kind:"delivered",from:o,to:o}:null}case"returned":return n?{kind:"returned",from:n,to:n}:null;case"ready_for_pickup":{let o=n??e.today;return{kind:"pickup",from:o,to:ri(o,e.today)}}default:break}let{today:r}=e,i=M(t);return i?!t.archived&&v(i.end,r)<0?{kind:"late",from:r,to:r,expected:i.end}:{kind:"eta",from:i.start,to:i.end}:(t.status==="attempted"||t.status==="exception")&&n?!t.archived&&v(n,r)<0?{kind:"late",from:r,to:r,expected:n,since:!0}:{kind:"status",from:n,to:n}:null}function Kt(t){return t.type==="parcel"?t.parcel.id:`return:${t.ret.id}`}function Re(t){return t.type==="parcel"&&t.placement.kind==="late"}function ks(t){return t.window_start??t.window_end??"~"}function ze(t,e){return t<e?-1:t>e?1:0}function za(t,e){return ze(ks(t.parcel),ks(e.parcel))||ze(k(t.parcel).toLowerCase(),k(e.parcel).toLowerCase())||ze(t.parcel.id,e.parcel.id)}function Ba(t,e){return ze(oe(t.ret).toLowerCase(),oe(e.ret).toLowerCase())||ze(t.ret.id,e.ret.id)}function Wa(t,e){let n=t.startCol-e.startCol||Number(Re(e))-Number(Re(t))||e.endCol-e.startCol-(t.endCol-t.startCol)||(t.type===e.type?0:t.type==="parcel"?-1:1);return n||(t.type==="parcel"&&e.type==="parcel"?za(t,e):t.type==="return"&&e.type==="return"?Ba(t,e):0)}function $s(t,e,n,r,i=[]){let o=ni(e),a=J(e,6),d=[];for(let m of t){if(m.not_mine||m.archived&&!r.showArchived)continue;let f=fe(m,n);!f||v(f.to,e)<0||v(f.from,a)>0||d.push({type:"parcel",parcel:m,members:[m],placement:f,startCol:Math.max(0,G(e,f.from)),endCol:Math.min(6,G(e,f.to)),continuesBefore:v(f.from,e)<0,continuesAfter:v(f.to,a)>0,lane:0})}let u=Ln(d,m=>On(m.parcel,m.placement.kind,m.placement.from,m.placement.to,m.placement.expected??"",m.placement.since?"since":"")).map(m=>({...m.reduce((_,w)=>Ve(w.parcel,_.parcel)<0?w:_),members:m.map(_=>_.parcel).sort(Ve)}));for(let m of i){if(m.archived&&!r.showArchived||v(m.day,e)<0||v(m.day,a)>0)continue;let f=G(e,m.day);u.push({type:"return",ret:m,day:m.day,startCol:f,endCol:f,continuesBefore:!1,continuesAfter:!1,lane:0})}u.sort(Wa);let h=[];for(let m of[...u.filter(Re),...u.filter(f=>!Re(f))]){let f=o.map((w,E)=>E).slice(m.startCol,m.endCol+1),_=h.find(w=>f.every(E=>!w[E]));_||(_=o.map(()=>!1),h.push(_));for(let w of f)_[w]=!0;m.lane=h.indexOf(_)}let g=o.map((m,f)=>u.filter(_=>_.startCol<=f&&f<=_.endCol).sort((_,w)=>_.lane-w.lane));return{start:e,end:a,days:o,items:u,lanes:h.length,perDay:g,busy:g.map(m=>m.length>0)}}function xs(t,e,n){let r=J(e,6),i=me(n.today)===e;return t.filter(o=>{if(!o.not_mine||o.restricted)return!1;let a=fe({...o,archived:!1},n);return a?v(a.to,e)>=0&&v(a.from,r)<=0:i&&te(o)}).sort((o,a)=>ze(k(o).toLowerCase(),k(a).toLowerCase())||ze(o.id,a.id))}function Gt(t,e){return t.attention.length>0||fe(t,e)?.kind==="late"}function Ss(t,e){let n=new Set;for(let r of t)Gt(r,e)&&n.add(r.shipment_group??r.id);return n.size}function Ts(t,e,n){let r=new Set,i=null;for(let o of t){let a=fe(o,n);!a||v(a.from,e)<=0||!Gt(o,n)||(r.add(o.shipment_group??o.id),(i===null||v(a.from,i)<0)&&(i=a.from))}return i===null?null:{count:r.size,first:i}}function zn(t){return t===null?s.stuckNoDays:t===1?s.stuckOne:p(s.stuckDays,{count:String(t)})}function Rs(t,e){switch(t.reason){case"window_missed":{let n=q(t.window_start,t.window_end,e);return n?p(s.noticeWindowMissed,{window:n}):s.windowMissedLabel}case"late":{if(!t.expected)return s.lateGroup;let n=T(t.expected,e,xe);return p(t.since?s.noticeLateSince:s.noticeLate,{date:n})}case"stuck":{let n=zn(t.days),r=se(t.last_news,e);return r?p(s.noticeStuck,{stuck:n,when:r}):p(s.noticeStuckNoWhen,{stuck:n})}case"delayed":{let n=se(t.at,e);return n?p(s.noticeDelayed,{when:n}):s.noticeDelayedNoWhen}}}function jt(t,e,n){return p(s.estimated,{date:P(t.start,t.end,e,n)})}function ja({low:t,high:e}){return t!==e?p(s.estimateDayRange,{low:String(t),high:String(e)}):t===0?s.estimateSameDay:t===1?s.estimateOneDay:p(s.estimateDays,{count:String(t)})}function As(t,e){let n=String(t.samples),r=A(e)??s.estimateThisCarrier,i=t.scope==="shop_carrier"?p(s.estimateShopCarrier,{count:n,carrier:r}):t.scope==="carrier"?p(s.estimateCarrier,{count:n,carrier:r}):p(s.estimateShop,{count:n}),o=t.basis==="ordered"?s.estimateAfterOrder:s.estimateAfterShipping;return p(s.estimateReason,{deliveries:i,days:ja(t),after:o})}var Be=_e(class extends le{constructor(t){if(super(t),t.type!==Y.ATTRIBUTE||t.name!=="class"||t.strings?.length>2)throw Error("`classMap()` can only be used in the `class` attribute and must be the only part in the attribute.")}render(t){return" "+Object.keys(t).filter(e=>t[e]).join(" ")+" "}update(t,[e]){if(this.st===void 0){this.st=new Set,t.strings!==void 0&&(this.nt=new Set(t.strings.join(" ").split(/\s/).filter(r=>r!=="")));for(let r in e)e[r]&&!this.nt?.has(r)&&this.st.add(r);return this.render(e)}let n=t.element.classList;for(let r of this.st)r in e||(n.remove(r),this.st.delete(r));for(let r in e){let i=!!e[r];i===this.st.has(r)||this.nt?.has(r)||(i?(n.add(r),this.st.add(r)):(n.remove(r),this.st.delete(r)))}return O}});function W(t){if(typeof t!="string")return null;let e=t.trim();if(!e)return null;let n;try{n=new URL(e)}catch{return null}return n.protocol!=="https:"||!n.hostname||n.username||n.password?null:n.href}var Es={parcel:/^p_[0-9a-f]{1,64}$/,return:/^ret_[0-9a-f]{1,64}$/};function Cs(t){return Object.hasOwn(Es,t)}function Ps(t){try{return decodeURIComponent(t.replaceAll("+"," "))}catch{return t}}function Ls(t){return t.replace(/^\?/,"").split("&").filter(e=>e!=="")}function Os(t){let e=t.indexOf("=");return Ps(e<0?t:t.slice(0,e))}function Is(t){for(let e of Ls(t)){let n=Os(e);if(!Cs(n))continue;let r=e.indexOf("="),i=r<0?"":Ps(e.slice(r+1));if(Es[n].test(i))return{kind:n,id:i}}return null}function Ns(t){let e=Ls(t),n=e.filter(r=>!Cs(Os(r)));return n.length===e.length?t:n.length?`?${n.join("&")}`:""}function qt(t){return`.chip[data-parcels~="${CSS.escape(t)}"] button.chip-main`}function Ms(t,e,n,r){let i=e?"true":"false";return l`<div class="merge-note">
    <ha-icon icon=${t.icon} aria-hidden="true"></ha-icon>
    <span class="merge-label"
      >${t.label}${t.detail?l` <span class="merge-detail">${t.detail}</span>`:c}</span
    >
    <button
      type="button"
      class="link-btn"
      aria-label=${t.undoLabel}
      aria-disabled=${i}
      @click=${n}
    >
      ${s.undo}
    </button>
    <button
      type="button"
      class="link-btn"
      aria-label=${t.keepLabel}
      aria-disabled=${i}
      @click=${r}
    >
      ${s.keep}
    </button>
  </div>`}function Ka(t,e,n){let r=n&&(t.tracking_number?.trim()??null)||null;return{title:r?`${e} ${r}`:e,detail:r}}function Ga(t,e,n){let{title:r,detail:i}=e;return Ms({icon:"mdi:call-merge",label:s.autoMerged,detail:i,undoLabel:p(s.undoMergeLabel,{title:r}),keepLabel:p(s.keepMergeLabel,{title:r})},n.busy,()=>n.onUndoMerge(t),()=>n.onKeepMerge(t))}function qa(t,e,n){let{title:r,detail:i}=e;return Ms({icon:"mdi:package-variant-closed-check",label:s.inferred,detail:i,undoLabel:p(s.undoInferredLabel,{title:r}),keepLabel:p(s.keepInferredLabel,{title:r})},n.busy,()=>n.onUndoInferred(t),()=>n.onKeepInferred(t))}function Va(t,e,n){let{title:r}=e,i=W(t.order_link),o=n.onAddNumber;return l`<div class="merge-note" data-awaiting-number>
    <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
    <span class="merge-label">${s.awaitingNumber}</span>
    ${i?l`<a
          class="link-btn"
          href=${i}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${`${p(s.openOrderPageLabel,{title:r})} ${s.opensInNewTab}`}
          >${s.openOrderPage}</a
        >`:c}
    ${o?l`<button
          type="button"
          class="link-btn"
          aria-label=${p(s.addTrackingNumberLabel,{title:r})}
          @click=${a=>o(t,a.currentTarget)}
        >
          ${s.addTrackingNumber}
        </button>`:c}
  </div>`}var Wn="\xA0";function Je(t,e){let{locale:n}=e,r=e.placement??null,i=e.members&&e.members.length>1?e.members:[t],o=i.length>1,a=Li(t,i),d=k(a),u=Un(a),h=Se(a),g=h===null&&!a.restricted?e.possibly??null:null,m=ps(a,{locale:n,placement:r,count:i.length,continuesBefore:e.continuesBefore,continuesAfter:e.continuesAfter,possibly:g}),f=os(a,{locale:n,placement:r,count:i.length,showStatus:e.showStatus,showRange:e.showRange,showEstimate:e.showEstimate}),_=rs(a,r,n),w={chip:!0,late:r?.kind==="late",attention:_!==null,"cont-before":e.continuesBefore===!0,"cont-after":e.continuesAfter===!0,returned:a.status==="returned"},E={...e.position,"--chip-color":Ye(a.status)},x=l`<span class="chip-row" aria-hidden=${a.restricted?"true":c}>
    ${e.continuesBefore?l`<span class="cont">‹</span>`:c}
    ${e.statusIcon?l`<ha-icon class="status-icon" icon=${Fi(a.status)} aria-hidden="true"></ha-icon>`:a.status==="delivered"?l`<span class="check">✓</span>`:c}
    <span class="chip-text">
      ${_?l`<span class="chip-flag">${_}</span>`:c}
      <span class=${Be({"chip-title":!0,unknown:!a.restricted&&Hn(a)===null})}
        >${Qe(a)}</span
      >
      <span class="chip-line">
        <span class="chip-meta">${f||Wn}</span>
        ${u?l`<span class="chip-pin">${u}</span>`:c}
      </span>
      <span
        class=${Be({"chip-items":!0,unknown:h===null&&g===null&&!a.restricted,possibly:g!==null})}
        >${h??g??(a.restricted?Wn:s.itemsNotKnown)}</span
      >
    </span>
    ${(a.ai||a.ai_filled)&&!a.restricted?l`<span class="badge ai">${s.aiBadge}</span>`:c}
    ${a.has_code&&!u&&!a.restricted?l`<ha-icon class="lock" icon="mdi:dialpad" title=${s.hasCode}></ha-icon>`:c}
    ${a.private||a.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
    ${e.continuesAfter?l`<span class="cont">›</span>`:c}
  </span>`;return a.restricted?l`<div class=${Be(w)} style=${Q(E)}>
      <div class="chip-main" title=${m}>
        <span class="sr-only">${m}</span>
        ${x}
      </div>
    </div>`:l`<div
    class=${Be(w)}
    style=${Q(E)}
    data-parcel-id=${a.id}
    data-parcels=${i.map(L=>L.id).join(" ")}
  >
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${m}
      title=${m}
      @click=${L=>e.onOpen(t,L.currentTarget)}
    >
      ${x}
    </button>
    ${i.map(L=>{let Le=Ka(L,d,o);return l`${L.auto_merged?Ga(L,Le,e):c}${L.inferred?qa(L,Le,e):c}${L.awaiting_number&&!L.restricted?Va(L,Le,e):c}`})}
  </div>`}function jn(t){return`.chip[data-return-id="${CSS.escape(t)}"] button.chip-main`}function Vt(t,e){let n=ys(t,e.locale,e.today),r=Se(t),i={chip:!0,return:!0,done:Te(t,e.today)},o={...e.position,"--chip-color":ms},a=l`<span class="chip-row" aria-hidden=${t.restricted?"true":c}>
    <ha-icon class="ret-icon" icon=${Xe}></ha-icon>
    <span class="chip-text">
      <span class="chip-title">${oe(t)}</span>
      <span class="chip-line">
        <span class="chip-meta">${vs(t,e.today)}</span>
      </span>
      <span class="chip-items">${r??Wn}</span>
    </span>
    ${t.private||t.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
  </span>`;return t.restricted?l`<div class=${Be(i)} style=${Q(o)}>
      <div class="chip-main" title=${n}>
        <span class="sr-only">${n}</span>
        ${a}
      </div>
    </div>`:l`<div class=${Be(i)} style=${Q(o)} data-return-id=${t.id}>
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${n}
      title=${n}
      @click=${d=>e.onOpen(t,d.currentTarget)}
    >
      ${a}
    </button>
  </div>`}function Ds(t,e){return e&&!t.restricted&&!t.archived&&te(t)&&M(t)===null}function Yt(t){return typeof t=="number"&&Number.isInteger(t)&&t>0?t:0}function Kn(t){let e=t!==null&&typeof t=="object"?t:{};return{read:Yt(e.read),queued:Yt(e.queued),gone:Yt(e.gone),failed:Yt(e.failed)}}function Qt(t,e,n){return t<=0?null:t===1?e:p(n,{count:t})}function Fs(t,e){if(t.read+t.gone+t.failed===0)return s.checkAgainNoEmails;let n=[Qt(t.read,s.checkAgainReadOne,s.checkAgainReadMany),Qt(t.gone,s.checkAgainGoneOne,s.checkAgainGoneMany),Qt(t.failed,s.checkAgainFailedOne,s.checkAgainFailedMany)];return t.queued>0?n.push(Qt(t.queued,s.checkAgainQueuedOne,s.checkAgainQueuedMany),e.mode==="suggest"?s.checkAgainSuggest:s.checkAgainAuto):t.read>0&&n.push(e.enabled?s.checkAgainNothingForAi:s.checkAgainAiOff),n.filter(r=>r!==null).join(" ")}function S(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)}function b(t){return typeof t=="string"?t:null}function $(t){return typeof t=="string"?t:""}function z(t){return Array.isArray(t)?t.filter(e=>typeof e=="string"):[]}function y(t){return typeof t=="string"&&t!==""?t:null}function ne(t){return Number.isSafeInteger(t)&&t>0?t:0}function Ya(t){return typeof t=="number"&&Number.isFinite(t)&&t>=0?t:null}function U(t,e){if(!Array.isArray(t))return[];let n=[];for(let r of t){let i=e(r);i!==null&&n.push(i)}return n}function Qa(t){if(!S(t))return null;let e=W(t.url);return e?{url:e,order:b(t.order)}:null}function Za(t){return t==="shop"||t==="return"||t==="shipment"||t==="quiet"?t:null}function Xa(t){return Pi.includes(t)?t:null}function et(t){return K(t)?t:null}function ft(t){return t==="ai"||t==="manual"||t==="seventeentrack"||t==="parcelapp"?t:"parser"}function Ja(t){return typeof t=="string"&&t?ft(t):null}function el(t){return!S(t)||!y(t.origin)?null:{origin:$(t.origin),at:$(t.at),reason:$(t.reason)}}function tl(t){if(!S(t))return null;let e=y(t.delivered);return e?{delivered:e,timeless:t.timeless===!0,place:y(t.place)}:null}function Gn(t){return Number.isSafeInteger(t)&&t>=0?t:null}function nl(t){return!S(t)||!Ut.includes(t.reason)?null:{reason:t.reason,expected:et(t.expected),since:t.since===!0,days:Gn(t.days),last_news:y(t.last_news),window_start:y(t.window_start),window_end:y(t.window_end),at:y(t.at)}}function rl(t){if(!S(t))return null;let e=et(t.start),n=et(t.end),r=Gn(t.low),i=Gn(t.high),o=t.basis==="shipped"||t.basis==="ordered"?t.basis:null,a=t.scope==="shop_carrier"||t.scope==="carrier"||t.scope==="shop"?t.scope:null;return!e||!n||n<e||r===null||i===null||r>i||!o||!a?null:{start:e,end:n,low:r,high:i,samples:ne(t.samples),basis:o,scope:a}}function il(t){if(!S(t))return null;let e=et(t.last_day);return e?{last_day:e,typical:t.typical===!0,report:t.report===!0}:null}function sl(t){if(!S(t))return null;let e=y(t.name);return e?{name:e,source:t.source==="seventeentrack"||t.source==="parcelapp"?t.source:"email",carrier:t.carrier===!0,count:Math.max(1,ne(t.count))}:null}function Zt(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,merchant:b(t.merchant),seller:b(t.seller),name:b(t.name),carrier:b(t.carrier),carrier_name:b(t.carrier_name),tracking_number:b(t.tracking_number),tracking_url:b(t.tracking_url),manage_url:W(t.manage_url),live_url:W(t.live_url),order_links:U(t.order_links,Qa),status:$(t.status),status_time:b(t.status_time),status_undated:t.status_undated===!0,status_timeless:t.status_timeless===!0,eta_start:b(t.eta_start),eta_end:b(t.eta_end),window_start:b(t.window_start),window_end:b(t.window_end),eta_source:Ja(t.eta_source),delivered_at:b(t.delivered_at),delivered_undated:t.delivered_undated===!0,delivered_timeless:t.delivered_timeless===!0,status_reported:t.status_reported===!0,next_attempt:et(t.next_attempt),collect_by:et(t.collect_by),left_at:Xa(t.left_at),inferred:t.inferred===!0,inferred_reason:Za(t.inferred_reason),delivered_by_hand:t.delivered_by_hand===!0,pickup_point:b(t.pickup_point),pickup_code:b(t.pickup_code),has_code:t.has_code===!0,order_numbers:z(t.order_numbers),references:z(t.references),items:z(t.items),private:t.private===!0,owners:z(t.owners),source:ft(t.source),ai:t.ai===!0,ai_filled:t.ai_filled===!0,auto_merged:el(t.auto_merged),provisional:t.provisional===!0,archived:t.archived===!0,not_mine:t.not_mine===!0,origins:z(t.origins),shipment_group:y(t.shipment_group),restricted:t.restricted===!0,senders:U(t.senders,sl),ordered_at:y(t.ordered_at),shipped_at:y(t.shipped_at),amazon_tracking:tl(t.amazon_tracking),awaiting_number:t.awaiting_number===!0,order_link:W(t.order_link),attention:U(t.attention,nl),estimate:rl(t.estimate),return_window:il(t.return_window),return_reminder:t.return_reminder===!0,home_event_at:y(t.home_event_at)}:null}function ol(t){return S(t)?{kind:$(t.kind),merchant:b(t.merchant),carrier:b(t.carrier),tracking_numbers:z(t.tracking_numbers),order_numbers:z(t.order_numbers),eta_start:b(t.eta_start),eta_end:b(t.eta_end),window_start:b(t.window_start),window_end:b(t.window_end),pickup_point:b(t.pickup_point),pickup_code:b(t.pickup_code),items:z(t.items),amazon_shipment_id:b(t.amazon_shipment_id),reference:b(t.reference)}:null}function al(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,created:$(t.created),received:b(t.received),sender:$(t.sender),sender_domain:$(t.sender_domain),sender_org:$(t.sender_org),subject:$(t.subject),mailbox_owner:b(t.mailbox_owner),reason:$(t.reason),authenticated:t.authenticated===!0,trusted_sender:t.trusted_sender===!0,known_sender:t.known_sender===!0,free_mail:t.free_mail===!0,checks:dl(t.checks),fill:t.fill===!0,errors:Hs(t.errors),notes:Hs(t.notes),source:t.source==="ai"?"ai":"parser",suggestion:ol(t.suggestion)}:null}var ll=/^[a-z0-9_]{1,40}$/;function Hs(t){if(!Array.isArray(t))return[];let e=t.filter(n=>typeof n=="string"&&ll.test(n));return[...new Set(e)]}function dl(t){if(!S(t))return null;let e=ne(t.headers),n=t.used;return{headers:e,servers:Array.isArray(t.servers)?t.servers.map(r=>typeof r=="string"?r:""):[],used:Number.isSafeInteger(n)&&n>=0&&n<e?n:null,dkim:$(t.dkim),dmarc:$(t.dmarc),spf:$(t.spf),originals:ne(t.originals)}}function cl(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,created:$(t.created),received:b(t.received),sender:$(t.sender),sender_domain:$(t.sender_domain),subject:$(t.subject),removed:t.removed===!0}:null}function ul(t){if(!S(t))return null;let e=y(t.id),n=Zt(t.parcel),r=U(t.candidates,Zt);return!e||!n||!r.length?null:{id:e,reason:$(t.reason),merchant:b(t.merchant),day:K(t.day)?t.day:null,parcel:n,candidates:r}}function pl(t){return t==="suggest"||t==="auto"?t:"off"}function hl(t,e=Date.now()){let n=S(t)?t:{},r=y(n.time_zone)??"UTC",i=K(n.today)?n.today:I(new Date(e).toISOString(),r)??"1970-01-01";return{user_is_admin:n.user_is_admin===!0,ai_enabled:n.ai_enabled===!0,ai_mode:pl(n.ai_mode),ai_queue:ne(n.ai_queue),ai_queue_seconds:Ya(n.ai_queue_seconds),dashboard_url:$(n.dashboard_url),seventeentrack:n.seventeentrack===!0,time_zone:r,today:i}}function ml(t){let e=S(t)?t:{};return{count:ne(e.count),senders:z(e.senders).filter(Boolean),unnamed:ne(e.unnamed),newest:b(e.newest)}}function Us(t){let e=S(t)?t:{};return{read:ne(e.read),failed:ne(e.failed),gone:ne(e.gone)}}function fl(t){if(!S(t))return null;let e=y(t.domain);return e?{domain:e,updated:b(t.updated)}:null}function zs(t){let e=S(t)?t:{};return{domain:$(e.domain),rechecking:ne(e.rechecking)}}function Bs(t,e=Date.now()){let n=S(t)?t:{};return{parcels:U(n.parcels,Zt),returns:U(n.returns,bl),review:U(n.review,al),merge_suggestions:U(n.merge_suggestions,ul),filtered:U(n.filtered,cl),ignored_senders:U(n.ignored_senders,fl),unread_emails:ml(n.unread_emails),settings:hl(n.settings,e)}}function gl(t){return t==="email"||t==="next_working_day"||t==="assumed"?t:null}function _l(t){return S(t)?{time:b(t.time),label:$(t.label),source:ft(t.source)}:null}function bl(t){if(!S(t))return null;let e=y(t.id);return!e||!K(t.day)?null:{id:e,merchant:b(t.merchant),carrier:b(t.carrier),carrier_name:b(t.carrier_name),tracking_number:b(t.tracking_number),tracking_url:b(t.tracking_url),day:t.day,pickup:K(t.pickup)?t.pickup:null,pickup_rule:gl(t.pickup_rule),started:b(t.started),received:t.received===!0,picked_up:b(t.picked_up),order_numbers:z(t.order_numbers),items:z(t.items),parcel_ids:z(t.parcel_ids),emails:U(t.emails,_l),private:t.private===!0,owners:z(t.owners),archived:t.archived===!0,restricted:t.restricted===!0}}function vl(t){return t==="inferred"||t==="inferred_return"||t==="inferred_shipment"||t==="quiet"||t==="home"?t:ft(t)}function yl(t){if(!S(t))return null;let e={time:$(t.time),status:$(t.status),source:vl(t.source),label:$(t.label),undated:t.undated===!0,timeless:t.timeless===!0};if(t.status!=="home")return e;let n=Ci.find(r=>r===t.home);return n?{...e,source:"home",label:"",undated:!1,timeless:!1,home:n}:null}function wl(t){return S(t)?{id:$(t.id),merchant:b(t.merchant),number:$(t.number),placed_at:b(t.placed_at),parcel_ids:z(t.parcel_ids)}:null}function kl(t){if(!Array.isArray(t)||t.length!==2)return null;let[e,n]=t.map(ne);return e&&n&&e<=n?[e,n]:null}function $l(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,label:$(t.label),source:ft(t.source),sender_name:y(t.sender_name),name:y(t.name),time:b(t.time),status:y(t.status),kind:y(t.kind),event_time:y(t.event_time),undated:t.undated===!0,timeless:t.timeless===!0,dayless:t.dayless===!0,eta_start:K(t.eta_start)?t.eta_start:null,eta_end:K(t.eta_end)?t.eta_end:null,window_start:y(t.window_start),window_end:y(t.window_end),carrier:y(t.carrier),carrier_name:y(t.carrier_name),tracking_number:y(t.tracking_number),reference:y(t.reference),merchant:y(t.merchant),sent_by:y(t.sent_by),seller:y(t.seller),order_numbers:z(t.order_numbers),items:z(t.items),pickup_point:y(t.pickup_point),shipment:kl(t.shipment),email:t.email===!0,edits:t.edits===!0,part_of:y(t.part_of),split_blocked:y(t.split_blocked)}:null}function Ws(t){if(!S(t))return null;let e=Zt(t.parcel);return e?{parcel:e,timeline:U(t.timeline,yl),orders:U(t.orders,wl),origins:U(t.origins,$l),contradicted:U(t.contradicted,y),elsewhere:U(t.elsewhere,y),merged_items_differ:t.merged_items_differ===!0}:null}var xl=6e4;function Ae(t){let e=t?.trim();return e||null}function Sl(t,e){let n=[t,...e],r=n.find(u=>u.status||u.kind)??t,i=n.find(u=>u.eta_start||u.window_start||u.window_end)??t,o=n.find(u=>u.carrier||u.carrier_name)??t,a=u=>n.find(h=>h[u]!==null&&h[u]!=="")?.[u]??t[u],d=u=>[...new Set(n.flatMap(h=>h[u]))];return{...t,status:r.status,kind:r.kind,event_time:r.event_time,undated:r.undated,timeless:r.timeless,dayless:r.dayless,eta_start:i.eta_start,eta_end:i.eta_end,window_start:i.window_start,window_end:i.window_end,carrier:o.carrier,carrier_name:o.carrier_name,tracking_number:a("tracking_number"),reference:a("reference"),merchant:a("merchant"),sent_by:a("sent_by"),seller:a("seller"),pickup_point:a("pickup_point"),shipment:a("shipment"),name:a("name"),order_numbers:d("order_numbers"),items:d("items")}}function Tl(t){return t.edits?s.originEdits:t.email?Ae(t.sender_name)??Ae(t.label)??s.originEmail:Ae(t.label)??$e(t.source)}function Rl(t,e){let n=[],i=(t.kind&&t.kind!=="unknown"&&t.kind!=="not_parcel"?ct(t.kind):"")||(t.status?V(t.status):"");if(i){n.push(i);let a=t.event_time?C(t.event_time):null,d=t.time?C(t.time):null;t.undated?n.push(t.timeless&&Z(t.event_time,e)||s.dateNotKnownInline):a!==null&&(d===null||Math.abs(a-d)>=xl)&&n.push(se(t.event_time,e))}if(t.eta_start){let a=P(t.eta_start,t.eta_end??t.eta_start,e);n.push(p(s.expectedOn,{date:a}))}let o=q(t.window_start,t.window_end,e);return o&&n.push(o),n.join(" \xB7 ")}function Al(t){let e=[],n=Ae(t.sent_by),r=Ae(t.merchant);n&&e.push(p(s.factSentBy,{name:n})),r&&r!==n&&e.push(p(s.factShop,{name:r}));let i=Ae(t.seller);i&&e.push(p(s.factSeller,{name:i}));for(let g of t.order_numbers){let m=Ue(g);m&&e.push(p(s.orderTail,{tail:m}))}if(t.shipment){let[g,m]=t.shipment;e.push(p(s.factShipment,{n:String(g),total:String(m)}))}let o=A(t),a=Ue(t.tracking_number);o&&a?e.push(p(s.factCarrierNumber,{carrier:o,tail:a})):o?e.push(o):a&&e.push(p(s.numberTail,{tail:a}));let d=Ue(t.reference);d&&e.push(p(s.factReference,{tail:d}));let u=Ae(t.pickup_point);u&&e.push(p(s.factPickup,{place:u}));let h=Ae(t.name);return h&&e.push(p(s.factName,{name:h})),e}function js(t,e){let n=new Set(t.map(o=>o.id)),r=new Map;for(let o of t)o.part_of&&o.part_of!==o.id&&n.has(o.part_of)&&r.set(o.part_of,[...r.get(o.part_of)??[],o]);let i=[];for(let o of t){if(o.part_of&&o.part_of!==o.id&&n.has(o.part_of))continue;let a=r.get(o.id)??[],d=Sl(o,a),u=Tl(d),h=null;o.source==="ai"?h="all":a.length&&(h="part"),i.push({ids:[o.id,...a.map(g=>g.id)],lead:o.id,header:u,when:se(o.time,e),said:Rl(d,e),facts:Al(d),items:d.items.filter(g=>g.trim()),ai:h,email:o.email,edits:o.edits,splitBlocked:o.split_blocked,sender:`${o.email?"email":o.source}:${u}`})}return i}function Ks(t){let e=new Map,n=new Map;for(let o of t){if(!o.email||o.edits)continue;let a=e.get(o.sender),d=[...o.facts,...o.items.map(u=>`\0${u}`)];a&&d.every(u=>a.has(u))&&n.set(o.sender,[...n.get(o.sender)??[],o]),e.set(o.sender,new Set([...a??[],...d]))}let r=new Map;for(let o of n.values())if(o.length>=2)for(let a of o)r.set(a.lead,o);let i=[];for(let o of t){let a=r.get(o.lead);if(!a){i.push({type:"row",row:o});continue}let d=a[a.length-1];d.lead===o.lead&&i.push({type:"repeats",key:d.lead,header:o.header,rows:a,latest:d})}return i}function Gs(t){let e=t.every(n=>n.email)?s.originsTitle:s.originsAndUpdatesTitle;return p(e,{count:String(t.length)})}function qs(t,e){let n=new Set(e);return t.filter(r=>n.has(r.lead)).flatMap(r=>r.ids)}function Vs(t){switch(t){case null:return null;case"nothing_left":return s.splitBlockedNothingLeft;case"shared_number":case"shared_shipment":return s.splitBlockedShared;default:return s.splitBlockedOther}}function Ys(t,e,n){let r=t.parcels[0];return t.review!==null?{notice:"review",follow:null,show:null}:t.parcels.includes(e)?{notice:"restored",follow:null,show:null}:r===void 0?{notice:"noParcel",follow:null,show:null}:n?{notice:"restored",follow:r,show:null}:{notice:"elsewhere",follow:null,show:r}}var El={restored:s.restoredNotice,elsewhere:s.restoredElsewhereNotice,review:s.restoredReviewNotice,noParcel:s.restoredNoParcelNotice},Qs={eta_start:"",eta_end:"",window_start:"",window_end:""},Cl=6;function Pl(t){return t.map((e,n)=>({entry:e,index:n,time:C(e.time)??-1/0})).sort((e,n)=>n.time-e.time||n.index-e.index).map(({entry:e})=>e)}function Ll(t,e){let n=[],r=new Map;for(let i of Pl(t)){if(!i.home){r=new Map,n.push(i);continue}let o=`${i.home} ${gi(i.time,e)}`,a=r.get(o);if(a)a.count+=1,a.first=i.time;else{let d={home:i.home,count:1,first:i.time,last:i.time};r.set(o,d),n.push(d)}}return n}function qn(t){let e=t.auto_merged;return e?JSON.stringify([t.id,e.origin,e.at]):null}var Vn=class extends de{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_parcelId:{state:!0},_details:{state:!0},_loading:{state:!0},_loadError:{state:!0},_mode:{state:!0},_copyState:{state:!0},_dateForm:{state:!0},_formError:{state:!0},_numberForm:{state:!0},_numberError:{state:!0},_mergeTarget:{state:!0},_mergeQuery:{state:!0},_mergeOlder:{state:!0},_mergeHint:{state:!0},_splitSelection:{state:!0},_pendingPrivate:{state:!0},_pendingReminder:{state:!0},_checking:{state:!0},_checkStatus:{state:!0},_originsOpen:{state:!0},_openFolds:{state:!0},_originNotice:{state:!0},_settledMerge:{state:!0}};static styles=[H,ye,R`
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
      .copy-status {
        flex-basis: 100%;
      }
      .switch-row {
        margin-top: 12px;
      }
      .origins > summary {
        cursor: pointer;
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
    `];_request=0;_checkRun=0;_loadedKey="";_rowsCache=null;constructor(){super(),this.snapshot=null,this.locale=Ge(void 0),this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._mode="view",this._copyState="idle",this._dateForm=Qs,this._formError=null,this._numberForm="",this._numberError=null,this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._splitSelection=[],this._pendingPrivate=null,this._pendingReminder=null,this._checking=!1,this._checkStatus=null,this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null}async open(e,n=null,r={}){this._parcelId=e,this._details=null,this._loadError=null,this._mode=r.mode==="number"&&this._parcel?.restricted!==!0?"number":"view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins(),this._load(),await this.showDialog(n),this.isOpen&&this._mode==="number"&&this.focusInDialog("[data-first]")}_switchTo(e){this._busy||e===this._parcelId||(this._parcelId=e,this._details=null,this._loadError=null,this._error=null,this._mode="view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkStatus=null,this._resetOrigins(),this._load(),this.focusAfterRender("[data-current-package]"))}_resetNumber(){this._numberForm="",this._numberError=null}_resetOrigins(){this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null}dialogClosed(){this._request+=1,this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._mode="view",this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins()}canLightDismiss(){return this._mode==="view"&&!this._busy}willUpdate(e){if(super.willUpdate(e),!e.has("snapshot")||!this.isOpen||!this.snapshot)return;this._pendingPrivate=null,this._pendingReminder=null;let n=this.snapshot.parcels.find(r=>r.id===this._parcelId);n&&JSON.stringify(n)!==this._loadedKey&&this._load()}get _parcel(){let e=this._parcelId;return e===null?null:this.snapshot?this.snapshot.parcels.find(n=>n.id===e)??null:this._details?.parcel??null}async _load(){let e=this.hass,n=this._parcelId;if(!e||n===null)return;let r=++this._request,i=this.snapshot?.parcels.find(o=>o.id===n);this._loadedKey=i?JSON.stringify(i):"",this._loading=!0,this._loadError=null;try{let o=await j(e,"get",{parcel_id:n});if(r!==this._request)return;let a=Ws(o);if(!a)throw new Error(s.unknownError);this._details=a}catch(o){r===this._request&&(this._loadError=re(o))}finally{r===this._request&&(this._loading=!1)}}renderContent(){let e=this._parcel;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?k(e):s.details}
          </h2>
          ${e?this._renderBadges(e):c}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${s.close}
          title=${s.close}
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
    `}_renderStatus(){let e=this._originNotice,n=this._busy?"true":"false";return l`<div class="dialog-status" role="status">
      ${e?l`<div class="alert" data-origin-notice>
            <ha-icon icon="mdi:email-check-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.text}</span>
            ${e.show?l`<button
                  type="button"
                  class="btn"
                  aria-label=${s.showOtherParcelLabel}
                  aria-disabled=${n}
                  @click=${()=>this._showParcel(e.show)}
                >
                  ${s.showOtherParcel}
                </button>`:c}
            ${e.undo?l`<button type="button" class="btn" aria-disabled=${n} @click=${e.undo}>
                  ${s.undo}
                </button>`:c}
            <button
              type="button"
              class="icon-btn"
              aria-label=${s.dismissMessage}
              title=${s.dismissMessage}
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
              aria-label=${s.dismissMessage}
              title=${s.dismissMessage}
              @click=${this._dismissCheckStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}_renderBadges(e){let n=e.ai?s.aiBadgeLabel:s.aiFilledLabel;return l`<div class="dialog-badges">
      <span class="badge" style=${Q({"--badge-color":Ye(e.status)})}>
        ${V(e.status)}
      </span>
      ${(e.ai||e.ai_filled)&&!e.restricted?l`<span class="badge ai" title=${n}>
            ${s.aiBadge}<span class="sr-only">, ${n}</span>
          </span>`:c}
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${s.private}
          </span>`:c}
      ${e.provisional?l`<span class="badge info">${s.provisional}</span>`:c}
      ${this._returnsOf(e).length?l`<span class="badge return">
            <ha-icon icon=${Xe} aria-hidden="true"></ha-icon>${s.returnBadge}
          </span>`:c}
      ${e.archived?l`<span class="badge">${s.archived}</span>`:c}
    </div>`}_returnsOf(e){return e.restricted?[]:ws(this.snapshot?.returns??[],e.id)}_renderBody(e){if(!e)return this.snapshot||!this._loading&&!this._loadError?l`<p class="empty">${s.notFound}</p>`:this._renderLoadState();switch(this._mode){case"date":return this._renderDateForm();case"number":return this._renderNumberForm();case"merge":return this._renderMerge(e);case"split":return this._renderSplit();case"archive":return l`<p>${s.archiveQuestion}</p>`;default:return this._renderView(e)}}_renderLoadState(){return this._loadError?l`<div class="alert error" role="alert">
        <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${p(s.detailsError,{message:this._loadError})}</span>
        <button type="button" class="btn" @click=${this._load}>${s.retry}</button>
      </div>`:l`<p class="empty" role="status">${s.loadingDetails}</p>`}_renderView(e){let n=e.restricted;return l`
      ${!n&&(e.ai||e.ai_filled)?l`<div class="alert">
            <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.ai?s.aiNotice:s.aiFilledNotice}</span>
            <button
              type="button"
              class="btn"
              aria-label=${e.ai?s.confirmLabel:s.confirmFilledLabel}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._confirm}
            >
              ${s.confirm}
            </button>
          </div>`:c}
      ${!n&&e.auto_merged?this._renderMergeNotice(e):c}
      ${!n&&e.inferred?this._renderInferredNotice(e):c}
      ${!n&&e.delivered_by_hand?this._renderHandNotice(e):c}
      ${!n&&e.not_mine?this._renderNotMineNotice(e):c}
      ${!n&&e.awaiting_number?this._renderAwaitingNotice(e):c}
      ${!n&&e.attention.length?this._renderAttentionNotice(e):c}
      ${!n&&e.provisional?l`<p class="hint">${s.provisionalHint}</p>`:c}
      ${n?c:this._renderPossible(e)}
      ${this._renderFacts(e)}
      ${n?c:l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              .checked=${D(this._pendingPrivate??e.private)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._togglePrivate}
            />
            <span>${s.fieldPrivate}</span>
          </label>`}
      ${!n&&e.return_window?l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              data-return-reminder
              .checked=${D(this._pendingReminder??e.return_reminder)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._toggleReminder}
            />
            <span
              >${e.return_window.report?s.fieldReportReminder:s.fieldReturnReminder}</span
            >
          </label>`:c}
      ${n?c:this._renderOrigins()}
      <h3 class="section-title">${s.timeline}</h3>
      ${this._details?this._renderTimeline(this._details.timeline):this._renderLoadState()}
    `}get _rows(){let e=this._details;if(!e)return[];let n=this._rowsCache;if(n?.details===e&&n.locale===this.locale)return n.rows;let r=js(e.origins,this.locale);return this._rowsCache={details:e,locale:this.locale,rows:r},r}get _splitRows(){return this._rows.filter(e=>!e.edits)}get _splitChosen(){let e=new Set(this._splitRows.map(n=>n.lead));return this._splitSelection.filter(n=>e.has(n))}_renderOrigins(){let e=this._rows;if(!e.length)return c;let n=this._splitRows.length>=2;return l`<details class="origins" .open=${this._originsOpen} @toggle=${this._onOriginsToggle}>
      <summary class="section-title" data-origins-summary>${Gs(e)}</summary>
      <p class="hint">${s.originsHint}</p>
      <ol class="origin-list">
        ${Ks(e).map(r=>this._renderOriginEntry(r,n))}
      </ol>
    </details>`}_renderOriginEntry(e,n){if(e.type==="row")return l`<li class="origin" data-origin=${e.row.lead}>
        ${this._renderOriginBody(e.row,!1)}${this._renderRowActions(e.row,n)}
      </li>`;let r=this._openFolds.has(e.key),i=e.latest.said;return l`<li class="origin fold">
      <span class="origin-line">
        <button
          type="button"
          class="link-btn fold-toggle"
          aria-expanded=${r?"true":"false"}
          @click=${()=>this._toggleFold(e.key)}
        >
          <ha-icon icon=${r?"mdi:chevron-up":"mdi:chevron-down"} aria-hidden="true"></ha-icon>
          ${p(s.originRepeats,{count:String(e.rows.length),sender:e.header})}
        </button>
        ${i?l`<span class="muted">· ${p(s.originRepeatsLatest,{said:i})}</span>`:c}
      </span>
      ${r?l`<ol class="origin-list">
            ${e.rows.map(o=>l`<li class="origin" data-origin=${o.lead}>
                ${this._renderOriginBody(o,!1)}${this._renderRowActions(o,n)}
              </li>`)}
          </ol>`:c}
    </li>`}_renderOriginBody(e,n){let r=c;e.items.length&&n?r=l`<span class="origin-line origin-items">
        ${e.items.map(o=>l`<span class="origin-item">${o}</span>`)}
      </span>`:e.items.length&&(r=l`<ul class="origin-items" aria-label=${s.originItems}>
        ${e.items.map(o=>l`<li>${o}</li>`)}
      </ul>`);let i=e.ai==="all"?s.originAiAll:s.originAiPart;return l`<span class="origin-line">
        <strong>${e.header}</strong>${e.when?l`<span class="muted"> · ${e.when}</span>`:c}${e.ai?l`<span class="muted"> · ${i}</span>`:c}
      </span>
      ${e.said?l`<span class="origin-line">${e.said}</span>`:c}
      ${e.facts.length?l`<span class="origin-line muted">${e.facts.join(" \xB7 ")}</span>`:c}
      ${r}`}_renderRowActions(e,n){let r=e.email&&this.snapshot?.settings.user_is_admin===!0;if(e.edits||!n&&!r)return c;let i=n?Vs(e.splitBlocked):null,o=this._busy?"true":"false",a=e.when?`${e.header} \xB7 ${e.when}`:e.header,d=c;return i?d=l`<span class="hint">${i}</span>`:n&&(d=l`<button
        type="button"
        class="btn"
        data-move
        aria-label=${p(s.moveToNewParcelLabel,{row:a})}
        aria-disabled=${o}
        @click=${()=>this._moveRow(e)}
      >
        ${s.moveToNewParcel}
      </button>`),l`<span class="row-actions">
      ${d}
      ${r?l`<button
            type="button"
            class="btn"
            data-remove
            aria-label=${p(s.removeFromParcelsLabel,{row:a})}
            aria-disabled=${o}
            @click=${()=>this._removeRow(e)}
          >
            ${s.removeFromParcels}
          </button>`:c}
    </span>`}_renderPossible(e){let n=this.snapshot?.merge_suggestions,r=Yi(e,Mn(n,e.id),this._dayContext());if(!r.length)return c;let i=this.locale,o=this._busy?"true":"false",a=k(e);return l`<section class="possible" aria-labelledby="possible-title">
      <h3 class="section-title" id="possible-title">${s.possibleMatches}</h3>
      ${Zi(r).map((d,u)=>{let h=`possible-hint-${u}`;return l`<p class="hint" id=${h}>${d.hint}</p>
          <ul class="possible-list" aria-labelledby=${h}>
            ${d.matches.map(g=>{let m=ht(g.parcel,i);return l`<li class="possible-item" data-possible=${g.parcel.id}>
                ${this._renderCandidateLines(g.parcel,e.id)}
                <span class="possible-actions">
                  <button
                    type="button"
                    class="btn"
                    data-accept
                    aria-label=${p(s.mergeSuggestedLabel,{candidate:m,title:a})}
                    aria-describedby=${h}
                    aria-disabled=${o}
                    @click=${()=>this._acceptPossible(g)}
                  >
                    ${s.mergeSuggested}
                  </button>
                  <button
                    type="button"
                    class="btn"
                    data-dismiss
                    aria-label=${p(s.notThisOneLabel,{candidate:m,title:a})}
                    aria-describedby=${h}
                    aria-disabled=${o}
                    @click=${()=>this._dismissPossible(g)}
                  >
                    ${s.notThisOne}
                  </button>
                </span>
              </li>`})}
          </ul>`})}
    </section>`}_renderMergeNotice(e){let n=Ht(e.auto_merged?.reason),r=this._mergeWaits(e)?"true":"false",i=k(e),o=this._details?.parcel.id===e.id&&this._details.merged_items_differ,a=n?p(o?s.mergedNoticeItems:s.mergedNotice,{reason:n}):o?s.mergedNoticeNoReasonItems:s.mergedNoticeNoReason;return l`<div class="alert warning">
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow">${a}</span>
      <button
        type="button"
        class="btn"
        aria-label=${p(s.undoMergeLabel,{title:i})}
        aria-disabled=${r}
        @click=${this._undoMerge}
      >
        ${s.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(s.keepMergeLabel,{title:i})}
        aria-disabled=${r}
        @click=${this._keepMerge}
      >
        ${s.keep}
      </button>
    </div>`}_renderInferredNotice(e){let n=this._busy?"true":"false",r=k(e);return l`<div class="alert warning">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${wi(e)}</span>
      <button
        type="button"
        class="btn"
        aria-label=${p(s.undoInferredLabel,{title:r})}
        aria-disabled=${n}
        @click=${this._undoDelivery}
      >
        ${s.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(s.keepInferredLabel,{title:r})}
        aria-disabled=${n}
        @click=${this._keepInferred}
      >
        ${s.keep}
      </button>
    </div>`}_renderHandNotice(e){return l`<div class="alert">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${s.handDeliveredNotice}</span>
      <button
        type="button"
        class="btn"
        data-undo-delivered
        aria-label=${p(s.undoHandDeliveredLabel,{title:k(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._undoDelivery}
      >
        ${s.undo}
      </button>
    </div>`}_renderNotMineNotice(e){return l`<div class="alert" data-not-mine>
      <ha-icon icon="mdi:package-variant-remove" aria-hidden="true"></ha-icon>
      <span class="grow">${s.notMineNotice}</span>
      <button
        type="button"
        class="btn"
        data-unarchive
        aria-label=${p(s.undoNotMineLabel,{title:k(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._unarchive}
      >
        ${s.undo}
      </button>
    </div>`}_renderAwaitingNotice(e){let n=k(e),r=W(e.order_link);return l`<div class="alert" data-awaiting-number>
      <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
      <div class="grow">
        <span>${r?s.awaitingNumberNotice:s.awaitingNumberNoLinkNotice}</span>
        <div class="alert-buttons">
          ${r?l`<a
                class="btn"
                href=${r}
                target="_blank"
                rel="noopener noreferrer"
                aria-label=${`${p(s.openOrderPageLabel,{title:n})} ${s.opensInNewTab}`}
              >
                ${s.openOrderPage}<ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
              </a>`:c}
          <button
            type="button"
            class="btn"
            data-mode="number"
            aria-label=${p(s.addTrackingNumberLabel,{title:n})}
            @click=${this._addNumber}
          >
            ${s.addTrackingNumber}
          </button>
        </div>
      </div>
    </div>`}_renderAttentionNotice(e){let n=this.locale;return l`<div class="alert warning" data-attention>
      <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
      <span class="grow">${e.attention.map(r=>Rs(r,n)).join(" ")}</span>
    </div>`}_renderFacts(e){let n=this.locale,r=M(e),i=r||e.restricted?null:e.estimate,o=q(e.window_start,e.window_end,n),a=A(e),d=e.restricted?null:W(e.tracking_url),u=e.restricted?null:W(e.manage_url),h=e.restricted?null:W(e.live_url),g=e.tracking_number?.trim()??"",m=this._details?.orders??[],f=Oi(this.snapshot?.parcels??[],e),_=this._details?.parcel.id===e.id?this._details.parcel:null,w=e.has_code?_?.pickup_code??null:null,E=this._returnsOf(e),x=(Oe,Ro)=>l`<div><dt>${Oe}</dt><dd>${Ro}</dd></div>`,L=Ri(e,n),Le=e.restricted?null:e.return_window,pr=Ai(e,this.snapshot?.settings.today??"",n),hr=Ei(e,n),mr=vi(e),fr=bi(e);return l`<dl class="facts">
      ${x(s.status,Ti(e,n))}
      ${L?x(s.delivered,L):c}
      ${Le?x(Le.report?s.reportBy:s.returnBy,this._returnWindowFact(Le)):c}
      ${pr?x(s.nextAttempt,pr):c}
      ${r?x(s.expected,`${P(r.start,r.end,n,xe)}${mr?` \xB7 ${mr}`:""}`):i?x(s.expected,l`${jt(i,n,xe)}
                <p class="hint" data-estimate-reason>${As(i,e)}</p>`):c}
      ${o?x(s.timeWindow,o):c}
      ${E.length?x(s.returnBadge,l`<ul>
              ${E.map(Oe=>this._renderReturnLink(Oe))}
            </ul>`):c}
      ${a||d||!e.restricted?x(s.carrier,l`${a??(e.restricted?"":s.notKnownYet)}${d?l`<a class="link" href=${d} target="_blank" rel="noopener noreferrer">
                  ${s.trackOnline}<span class="sr-only"> ${s.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}${u&&u!==d?l`<a
                  class="link"
                  href=${u}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-manage
                >
                  ${s.manageDelivery}<span class="sr-only"> ${s.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}${h&&h!==d&&h!==u?l`<a
                  class="link"
                  href=${h}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-live
                >
                  ${s.trackLive}<span class="sr-only"> ${s.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
      ${g?l`<div>
            <dt><label for="tracking-number">${s.trackingNumber}</label></dt>
            <dd class="copy-row">
              <input id="tracking-number" readonly .value=${g} spellcheck="false" />
              <button
                type="button"
                class="btn"
                aria-label=${s.copyTrackingNumber}
                @click=${this._copy}
              >
                <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${s.copy}
              </button>
              <span class="copy-status hint" role="status">
                ${this._copyState==="copied"?s.copied:this._copyState==="failed"?s.copyFailed:""}
              </span>
            </dd>
          </div>`:c}
      ${f.length?x(s.packagesInShipment,l`<ul class="packages">
              ${f.map(Oe=>this._renderPackage(Oe,e.id))}
            </ul>`):c}
      ${e.merchant?x(s.merchant,e.merchant):c}
      ${e.seller?x(s.seller,e.seller):c}
      ${fr?x(s.parcelAppName,fr):c}
      ${this._renderOrders(e,m,x)}
      ${e.references.length?x(s.references,e.references.join(", ")):c}
      ${e.items.length?x(s.items,l`<ul>
              ${e.items.map(Oe=>l`<li>${Oe}</li>`)}
            </ul>`):c}
      ${e.pickup_point?x(s.pickupPoint,e.pickup_point):c}
      ${hr?x(s.collectBy,hr):c}
      ${w?x(s.pickupCode,w):c}
      ${e.restricted?c:x(s.parcelId,e.id)}
    </dl>`}_renderOrders(e,n,r){let i=this.locale,o=e.restricted?[]:e.order_links;if(!n.length&&!o.length)return e.order_numbers.length?r(s.orders,e.order_numbers.join(", ")):c;let a=n.length?n.map(u=>({number:u.number,placed:u.placed_at})):e.order_numbers.map(u=>({number:u,placed:null})),d=o.filter(u=>u.order===null);return r(s.orders,l`<ul>
        ${a.map(u=>{let h=o.find(g=>g.order===u.number);return l`<li>
            ${u.number}${u.placed?` \xB7 ${N(u.placed,i)}`:""}
            ${h?this._renderOrderLink(h,s.openOrder):c}
          </li>`})}
        ${d.map(u=>l`<li>${this._renderOrderLink(u,s.openOrders)}</li>`)}
      </ul>`)}_renderOrderLink(e,n){let r=W(e.url);return r?l`<a class="link" href=${r} target="_blank" rel="noopener noreferrer" data-order-link>
          ${n}<span class="sr-only">${e.order?` ${e.order}`:""} ${s.opensInNewTab}</span>
          <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
        </a>`:c}_renderReturnLink(e){let n=this.snapshot?.settings.today??"",r=`${mt(e,n)} \xB7 ${T(e.day,this.locale)}`;return e.restricted?l`<li>${r}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openReturn(e.id)}
      >
        ${r}
      </button>
    </li>`}_openReturn(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(ei,{detail:e})))}_renderPackage(e,n){let r=this.locale,i=e.tracking_number?.trim()||k(e),o=M(e),a=e.delivered_undated?e.delivered_timeless&&Z(e.delivered_at,r,we)||s.dateNotKnownInline:e.delivered_at?N(e.delivered_at,r):o?P(o.start,o.end,r):"",d=[V(e.status),a].filter(Boolean).join(" \xB7 ");return e.id===n?l`<li aria-current="true" tabindex="-1" data-current-package>
        <strong>${i}</strong>${d?` \xB7 ${d}`:""}
      </li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-label=${p(s.showPackage,{name:i})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._switchTo(e.id)}
      >
        ${i}</button
      >${d?` \xB7 ${d}`:""}
    </li>`}_renderTimeline(e){if(!e.length)return l`<p class="muted">${s.noTimeline}</p>`;let n=this.locale;return l`<ol class="timeline">
      ${Ll(e,n).map(r=>{if("count"in r)return this._renderNotes(r,n);let i=V(r.status),o=r.label.trim(),d=[r.undated?r.timeless&&Z(r.time,n,we)||s.dateNotKnown:N(r.time,n),$e(r.source)].filter(Boolean).join(" \xB7 ");return l`<li style=${Q({"--dot-color":Ye(r.status)})}>
          <span class="dot" aria-hidden="true"></span>
          <div class="entry-title">${i}</div>
          ${o&&o!==i?l`<div>${o}</div>`:c}
          ${d?l`<div class="entry-meta">${d}</div>`:c}
        </li>`})}
    </ol>`}_renderNotes(e,n){let r=yi(e.home),i=e.count===1?r:p(e.count===2?s.homeTwice:s.homeTimes,{note:r,count:e.count}),a=[e.count===1?N(e.last,n):fi(e.first,e.last,n),$e("home")].filter(Boolean).join(" \xB7 ");return l`<li class="note" style=${Q({"--dot-color":Ye("home")})}>
      <span class="dot" aria-hidden="true"></span>
      <div class="entry-title">${i}</div>
      <div class="entry-meta">${a}</div>
    </li>`}_renderDateForm(){let e=this._dateForm,n=this._formError,r=(i,o,a,d=!1)=>{let u=n?.field===i;return l`<label class="field">
        <span class="field-label">${o}</span>
        <input
          type=${a}
          name=${i}
          .value=${D(e[i])}
          ?data-first=${d}
          aria-invalid=${u?"true":"false"}
          aria-describedby=${u?"date-error":c}
          @input=${this._onDateInput}
        />
      </label>`};return l`<form id="date-form" novalidate @submit=${this._saveDate}>
      <div class="form-grid">
        ${r("eta_start",s.fieldEtaStart,"date",!0)}
        ${r("eta_end",s.fieldEtaEnd,"date")}
        ${r("window_start",s.fieldWindowStart,"time")}
        ${r("window_end",s.fieldWindowEnd,"time")}
      </div>
      ${n?l`<div class="alert error" id="date-error" role="alert">
            <span class="grow">${n.message}</span>
          </div>`:c}
    </form>`}_renderNumberForm(){let e=this._numberError;return l`<form id="number-form" novalidate @submit=${this._saveNumber}>
      <label class="field">
        <span class="field-label">${s.fieldTrackingNumber}</span>
        <input
          name="tracking_number"
          required
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          data-first
          .value=${D(this._numberForm)}
          aria-invalid=${e?"true":"false"}
          aria-describedby=${e?"number-error number-hint":"number-hint"}
          @input=${this._onNumberInput}
        />
      </label>
      <p class="hint" id="number-hint">${s.addTrackingNumberHint}</p>
      ${e?l`<div class="alert error" id="number-error" role="alert">
            <span class="grow">${e}</span>
          </div>`:c}
    </form>`}_renderMerge(e){let{pool:n,shown:r,target:i}=this._mergeChoice(e),o=n.likely.length+n.older.length;if(!o)return l`<p class="empty">${s.noMergeCandidates}</p>`;let a=this._mergeQuery.trim()!=="",d=o>Cl,u=this._mergeOlder&&!a?n.likely.length:-1,h=!a&&!this._mergeOlder&&n.older.length>0,g=pt(e,this.locale);return l`<p id="merge-intro">${s.mergeIntro}</p>
      ${g?l`<p class="hint" id="merge-evidence" data-amazon-tracking>${g}</p>`:c}
      ${d?l`<label class="field">
            <span class="field-label">${s.mergeSearch}</span>
            <input
              type="search"
              data-first
              autocomplete="off"
              placeholder=${s.mergeSearchPlaceholder}
              .value=${D(this._mergeQuery)}
              @input=${this._onMergeQuery}
            />
          </label>`:c}
      <fieldset class="merge-list" aria-describedby=${g?"merge-intro merge-evidence":"merge-intro"}>
        <legend class="sr-only">${s.mergeChoose}</legend>
        ${r.map((m,f)=>this._renderCandidate(m,e.id,{checked:m.id===i,first:!d&&f===0,olderFirst:f===u}))}
        ${a&&!r.length?l`<p class="empty">${s.mergeNoMatch}</p>`:c}
      </fieldset>
      ${h?l`<button
            type="button"
            class="link-btn"
            ?data-first=${!d&&!r.length}
            @click=${this._showOlderMerge}
          >
            ${p(s.mergeShowOlder,{count:String(n.older.length)})}
          </button>`:c}
      ${this._mergeHint&&!i?l`<p class="hint merge-hint" role="alert">${s.mergeChooseFirst}</p>`:c}`}_renderCandidate(e,n,r){return l`<label class="merge-option">
      <input
        type="radio"
        name="merge-target"
        value=${e.id}
        .checked=${D(r.checked)}
        ?data-first=${r.first}
        ?data-older-first=${r.olderFirst}
        @change=${this._onMergeTarget}
      />
      ${this._renderCandidateLines(e,n)}
    </label>`}_renderCandidateLines(e,n){let r=Ze(e,this.locale),i=r.items?null:hs(Qi(this.snapshot?.merge_suggestions,e.id,n)),o=pt(e,this.locale),a=Gi(e.id,this._ruledOut(n),this._pointsElsewhere(n));return l`<span class="merge-lines">
      <span class="merge-line"><strong>${r.title}</strong> · ${r.when}</span>
      ${a==="ruled_out"?l`<span class="merge-line ruled-out" data-ruled-out>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${s.amazonRulesOut}</span>
          </span>`:c}
      ${a==="elsewhere"?l`<span class="merge-line ruled-out" data-points-elsewhere>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${s.amazonPointsElsewhere}</span>
          </span>`:c}
      <span class="merge-line muted">${r.carrier}</span>
      ${o?l`<span class="merge-line muted" data-amazon-tracking>${o}</span>`:c}
      ${r.emails?l`<span class="merge-line muted">${r.emails}</span>`:c}
      <span class="merge-line items ${r.items?"":"muted"}">
        ${r.items??r.noItems}
      </span>
      ${i?l`<span class="merge-line items" data-also>${i}</span>`:c}
    </span>`}_dayContext(){let e=this.snapshot?.settings;return{today:e?.today??"",timeZone:e?.time_zone??Intl.DateTimeFormat().resolvedOptions().timeZone}}_renderSplit(){return l`<fieldset aria-describedby="split-hint">
        <legend>${s.splitIntro}</legend>
        <div class="split-list">
          ${this._splitRows.map((e,n)=>l`<label class="check-row split-row">
              <input
                type="checkbox"
                .value=${e.lead}
                .checked=${D(this._splitSelection.includes(e.lead))}
                ?data-first=${n===0}
                @change=${this._onSplitChange}
              />
              <span class="origin-body">${this._renderOriginBody(e,!0)}</span>
            </label>`)}
        </div>
      </fieldset>
      <p class="hint" id="split-hint">${s.splitHint}</p>`}_renderActions(e){let n=this._busy?"true":"false",r=l`<button type="button" class="btn" data-cancel @click=${this._backToView}>
      ${s.cancel}
    </button>`;switch(this._mode){case"date":case"number":return l`<div class="dialog-actions">
          ${r}
          <button
            type="submit"
            form=${`${this._mode}-form`}
            class="btn primary"
            aria-disabled=${n}
          >
            ${s.save}
          </button>
        </div>`;case"merge":{let{pool:i,target:o}=this._mergeChoice(e);return l`<div class="dialog-actions">
          ${r}
          ${i.likely.length+i.older.length?l`<button
                type="button"
                class="btn primary"
                aria-disabled=${this._busy||!o?"true":"false"}
                @click=${this._merge}
              >
                ${s.mergeConfirm}
              </button>`:c}
        </div>`}case"split":{let i=Rn(this._splitChosen,this._splitRows.length);return l`<div class="dialog-actions">
          ${r}
          <button
            type="button"
            class="btn primary"
            aria-disabled=${this._busy||!i?"true":"false"}
            @click=${this._split}
          >
            ${s.splitConfirm}
          </button>
        </div>`}case"archive":return l`<div class="dialog-actions">
          ${r}
          <button
            type="button"
            class="btn primary danger"
            aria-disabled=${n}
            @click=${this._archive}
          >
            ${s.archive}
          </button>
        </div>`;default:{let i=this._splitRows.length>=2;return l`<div class="dialog-actions" role="group" aria-label=${s.actions}>
          <button type="button" class="btn" data-mode="date" @click=${this._editDate}>
            ${s.editDate}
          </button>
          ${Ds(e,this.snapshot?.settings.user_is_admin===!0)?l`<button
                type="button"
                class="btn"
                data-check-again
                title=${s.checkAgainHint}
                aria-disabled=${n}
                @click=${this._checkAgain}
              >
                ${this._checking?s.checkingAgain:s.checkAgain}
              </button>`:c}
          <button type="button" class="btn" data-mode="merge" @click=${this._startMerge}>
            ${s.mergeWith}
          </button>
          ${i?l`<button type="button" class="btn" data-mode="split" @click=${this._startSplit}>
                ${s.split}
              </button>`:c}
          ${e.archived?c:l`<button
                type="button"
                class="btn danger"
                data-mode="archive"
                @click=${this._startArchive}
              >
                ${s.archive}
              </button>`}
          ${He(e.status)?l`<span class="spacer"></span>
                <button
                  type="button"
                  class="btn"
                  aria-disabled=${n}
                  @click=${this._markDelivered}
                >
                  <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${s.markDelivered}
                </button>`:c}
        </div>`}}}_setMode(e){this._mode=e,this._error=null,this._formError=null,this.focusAfterRender(e==="archive"?"[data-cancel]":"[data-first], [data-cancel]")}_backToView(){let e=this._mode;this._mode="view",this._error=null,this._formError=null,this._resetNumber(),this.focusAfterRender(`[data-mode="${e}"]`)}_editDate(){let e=this._parcel;this._dateForm=e?oi(e):Qs,this._setMode("date")}_addNumber(){this._resetNumber(),this._setMode("number")}_startMerge(){this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._setMode("merge")}_startSplit(){this._splitSelection=[],this._setMode("split")}_startArchive(){this._setMode("archive")}_parcelService(e,n,r,i){let o=this.hass,a=this._parcel;!o||!a||this.runAction(()=>X(o,e,{parcel_id:a.id,...n}),r,i)}_confirm(){this._parcelService("update",{confirm:!0})}_mergeWaits(e){return this._busy||this._settledMerge!==null&&this._settledMerge===qn(e)}_undoMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let n=qn(e);this._originNotice=null,this._parcelService("undo_merge",{},()=>{this._settledMerge=n,this._originNotice={text:s.mergeUndoneNotice,undo:null,show:null}})}_keepMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let n=qn(e);this._parcelService("update",{confirm_merge:!0},()=>{this._settledMerge=n})}_unarchive(){this._parcelService("unarchive",{})}_undoDelivery(){this._parcelService("undo_delivery",{})}_keepInferred(){this._parcelService("update",{confirm_delivery:!0})}_markDelivered(){this._parcelService("mark_delivered",{})}async _checkAgain(){let e=this.hass,n=this._parcel;if(!e||!n||this._busy)return;let r=++this._checkRun,i=Kn(null);this._checkStatus=null,this._checking=!0,await this.runAction(async()=>{let o=await j(e,"parcel/check_again",{parcel_id:n.id});i=Kn(o)},()=>{let o=this.snapshot?.settings;this._checkStatus=Fs(i,{enabled:o?.ai_enabled===!0,mode:o?.ai_mode??"off"})}),r===this._checkRun&&(this._checking=!1)}_dismissCheckStatus(){this._checkStatus=null}_archive(){this._parcelService("archive",{},()=>this.closeDialog())}_onPrivateClick(e){this._busy&&e.preventDefault()}_returnWindowFact(e){let n=this.snapshot?.settings.today??"",r=n?G(n,e.last_day):null,i=r===null?"":r<=0?s.returnLastDay:r===1?s.returnOneDayLeft:p(s.returnDaysLeft,{count:String(r)}),o=e.report?s.reportTypicalHint:s.returnTypicalHint;return l`${T(e.last_day,this.locale,xe)}${i?` \xB7 ${i}`:""}${e.typical?l`<p class="hint" data-return-hint>${o}</p>`:c}`}_toggleReminder(e){let n=e.currentTarget.checked,r=this.hass,i=this._parcel;!r||!i||this._busy||(this._pendingReminder=n,this.runAction(async()=>{try{await X(r,"update",{parcel_id:i.id,return_reminder:n})}catch(o){throw this._pendingReminder=null,o}}))}_togglePrivate(e){let n=e.currentTarget.checked,r=this.hass,i=this._parcel;!r||!i||this._busy||(this._pendingPrivate=n,this.runAction(async()=>{try{await X(r,"update",{parcel_id:i.id,private:n})}catch(o){throw this._pendingPrivate=null,o}}))}_onDateInput(e){let n=e.currentTarget,r=n.name;this._dateForm={...this._dateForm,[r]:n.value},this._formError=null}_saveDate(e){e.preventDefault();let n=this._parcel;if(!n||this._busy)return;let r=this._dateForm,i=It(r);if(i){this._formError=i,this.focusAfterRender(`[name="${i.field}"]`);return}let o=ai(n.id,r);this._parcelService("update",o,()=>this._backToView())}_onNumberInput(e){let n=e.currentTarget;n.value!==this._numberForm&&(this._numberError=null),this._numberForm=n.value}_saveNumber(e){if(e.preventDefault(),!this._parcel||this._busy)return;let n=this._numberForm.trim(),r=si(n);if(this._numberError=r,r){this.focusAfterRender('[name="tracking_number"]');return}this._parcelService("update",{tracking_number:n},()=>this._numberSaved(),i=>{this._numberError=i,this.focusAfterRender('[name="tracking_number"]')})}_numberSaved(){this._mode="view",this._resetNumber(),this.focusAfterRender('[data-mode="date"]')}_mergePool(e){let n=this.snapshot;if(!n)return{likely:[],older:[]};let r=new Set([...this._ruledOut(e.id),...this._pointsElsewhere(e.id)]);return Ki(n.parcels,e,this._dayContext(),r)}_ruledOut(e){let n=this._details;return new Set(n?.parcel.id===e?n.contradicted:[])}_pointsElsewhere(e){let n=this._details;return new Set(n?.parcel.id===e?n.elsewhere:[])}_mergeChoice(e){let n=this._mergePool(e),r=this._mergeQuery.trim(),i=n.likely;r?i=qi([...n.likely,...n.older],r):this._mergeOlder&&(i=[...n.likely,...n.older]);let o=i.some(a=>a.id===this._mergeTarget)?this._mergeTarget:"";return{pool:n,shown:i,target:o}}_onMergeTarget(e){this._mergeTarget=e.currentTarget.value,this._mergeHint=!1}_onMergeQuery(e){this._mergeQuery=e.currentTarget.value}_showOlderMerge(){this._mergeOlder=!0,this.focusAfterRender("[data-older-first]")}_acceptPossible(e){let n=this.hass;if(!n)return;let r=null;this.runAction(async()=>{let i=await j(n,"suggestion/accept",{suggestion_id:e.suggestionId,parcel_id:e.candidateId});r=typeof i?.parcel_id=="string"?i.parcel_id:null},()=>{r!==null&&r!==this._parcelId&&(this._parcelId=r,this._details=null,this._loadError=null,this._load()),this.focusAfterRender("[data-autofocus]")})}_dismissPossible(e){let n=this.hass;n&&this.runAction(()=>j(n,"suggestion/dismiss",{suggestion_id:e.suggestionId,parcel_id:e.candidateId}),()=>{this.focusAfterRender("[data-autofocus]")})}_merge(){let e=this.hass,n=this._parcel;if(!e||!n)return;let{target:r}=this._mergeChoice(n);if(!r){this._mergeHint=!0,this.focusAfterRender('input[name="merge-target"]');return}this.runAction(()=>X(e,"merge",{parcel_ids:[n.id,r]}),()=>this._backToView())}_onSplitChange(e){let n=e.currentTarget,r=this._splitSelection.filter(i=>i!==n.value);this._splitSelection=n.checked?[...r,n.value]:r}_split(){let e=this._splitRows,n=this._splitChosen;Rn(n,e.length)&&this._parcelService("split",{origins:qs(e,n)},()=>this._backToView())}_onOriginsToggle(e){this._originsOpen=e.currentTarget.open}_toggleFold(e){let n=new Set(this._openFolds);n.delete(e)||n.add(e),this._openFolds=n}_dismissOriginNotice(){this._originNotice=null}_showParcel(e){e!==null&&this._switchTo(e)}async _focusOrigins(){if(await this.updateComplete,!this.isOpen)return;let e=this.renderRoot.querySelector("dialog [data-origins-summary]");e?e.focus():this.focusInDialog("[data-autofocus]")}_moveRow(e){let n=this.hass,r=this._parcel;if(!n||!r||this._busy)return;let i=r.id,o=null;this._originNotice=null,this.runAction(async()=>{o=await zr(n,"split",{parcel_id:i,origins:e.ids})},()=>{let a=o;this._originNotice={text:s.movedNotice,undo:a===null?null:()=>this._moveBack(i,a),show:a},this._load(),this._focusOrigins()})}_moveBack(e,n){let r=this.hass;!r||this._busy||this.runAction(()=>X(r,"merge",{parcel_ids:[e,n]}),()=>{this._originNotice={text:s.movedBackNotice,undo:null,show:null},this._load(),this._focusOrigins()})}_removeRow(e){let n=this.hass,r=this._parcel;if(!n||!r||this._busy)return;let i=r.id,o=null,a=!0;this._originNotice=null,this.runAction(async()=>{let d=await j(n,"origin/remove",{parcel_id:i,origin_id:e.lead});o=typeof d?.filtered_id=="string"?d.filtered_id:null,a=typeof d?.parcel_id=="string"},()=>{let d=o;this._originNotice={text:a?s.removedNotice:s.removedGoneNotice,undo:d===null?null:()=>this._restoreRow(d,i),show:null},a&&this._load(),this._focusOrigins()})}_restoreRow(e,n){let r=this.hass;if(!r||this._busy)return;let i=null,o=[];this.runAction(async()=>{let a=await j(r,"review/restore",{filtered_id:e});i=typeof a?.review_id=="string"?a.review_id:null;let d=a?.parcel_ids;o=Array.isArray(d)?d.filter(u=>typeof u=="string"):[]},()=>{let a=this._parcelId===n&&!this.snapshot?.parcels.some(u=>u.id===n),d=Ys({review:i,parcels:o},n,a);d.follow!==null&&(this._parcelId=d.follow,this._details=null,this._loadError=null),this._originNotice={text:El[d.notice],undo:null,show:d.show},this._load(),this._focusOrigins()})}async _copy(e){let n=e.currentTarget,r=this._parcel?.tracking_number?.trim();if(!r)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(r),this._copyState="copied";return}catch{}let i=this.renderRoot.querySelector("#tracking-number");i?.focus(),i?.select();let o=!1;try{o=document.execCommand("copy")}catch{o=!1}this._copyState=o?"copied":"failed",o&&n.focus()}};F("parcels-details-dialog",Vn);var Yn=["all","active","recent","attention","completed"],Xt={all:s.filterAll,active:s.filterActive,recent:s.filterRecent,attention:s.filterAttention,completed:s.filterCompleted},Zs={recent:s.filterRecentHint,attention:s.filterAttentionHint},Jt="parcels-filter",en="parcels-filter-changed";function Qn(t){return typeof t=="string"&&Yn.includes(t)}function Xs(){try{return globalThis.localStorage??null}catch{return null}}function tn(t=Xs()){try{let e=t?.getItem(Jt);return Qn(e)?e:"all"}catch{return"all"}}function Js(t,e=Xs(),n=globalThis.window??null){try{e?.setItem(Jt,t)}catch{}n?.dispatchEvent(new CustomEvent(en,{detail:t}))}function Ol(t,{today:e,timeZone:n}){let r=me(e),i=J(r,6),o=d=>d!==null&&v(d,r)>=0&&v(d,i)<=0;if(o(I(t.status_time,n))||o(I(t.delivered_at,n))||fe(t,{today:e,timeZone:n})?.kind==="late")return!0;let a=M(t);return a!==null&&v(a.start,i)<=0&&v(a.end,r)>=0}function eo(t,e,n){switch(e){case"active":return He(t.status)&&!t.not_mine;case"attention":return!t.not_mine&&Gt(t,n);case"completed":return!He(t.status);case"recent":return Ol(t,n);default:return!0}}function to(t,e,{today:n}){switch(e){case"active":return!Te(t,n);case"completed":return Te(t,n);case"attention":return!1;case"recent":{let r=me(n);return v(t.day,r)>=0&&v(t.day,J(r,6))<=0}default:return!0}}var Zn=class extends de{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_returnId:{state:!0},_mode:{state:!0}};static styles=[H,ye,R`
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
    `];constructor(){super(),this.snapshot=null,this.locale=Ge(void 0),this._returnId=null,this._mode="view"}async open(e,n=null){this._returnId=e,this._mode="view",await this.showDialog(n)}dialogClosed(){this._returnId=null,this._mode="view"}canLightDismiss(){return this._mode==="view"&&!this._busy}get _return(){let e=this._returnId;return e===null?null:this.snapshot?.returns.find(n=>n.id===e)??null}renderContent(){let e=this._return,n=this.snapshot?.settings.today??"";return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?oe(e):s.returnDetails}
          </h2>
          ${e?this._renderBadges(e,n):c}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${s.close}
          title=${s.close}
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
      ${e?this._renderActions(e,n):c}
    `}_renderBadges(e,n){return l`<div class="dialog-badges">
      <span class="badge return">
        <ha-icon icon=${Xe} aria-hidden="true"></ha-icon>${mt(e,n)}
      </span>
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${s.private}
          </span>`:c}
      ${e.archived?l`<span class="badge">${s.archived}</span>`:c}
    </div>`}_renderBody(e){return e?this._mode==="remove"?l`<p>${s.removeReturnQuestion}</p>`:l`<p class="hint">${s.returnHint}</p>
      ${this._renderFacts(e)}`:l`<p class="empty">${s.returnNotFound}</p>`}_renderFacts(e){let n=this.locale,r=(h,g)=>l`<div><dt>${h}</dt><dd>${g}</dd></div>`,i=Bn(e.pickup_rule),o=e.restricted?null:A(e),a=e.restricted?null:W(e.tracking_url),d=e.tracking_number?.trim()??"",u=this._parcels(e);return l`<dl class="facts">
      ${e.pickup?r(s.pickup,l`${T(e.pickup,n)}${i?l`<div class="hint">${i}</div>`:c}`):c}
      ${e.picked_up?r(s.returnPickedUpAt,N(e.picked_up,n)):c}
      ${e.started?r(s.returnStartedDay,N(e.started,n)):c}
      ${o||a?r(s.returnCarrier,l`${o??""}${a?l`<a class="link" href=${a} target="_blank" rel="noopener noreferrer">
                  ${s.trackOnline}<span class="sr-only"> ${s.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
      ${d?r(s.trackingNumber,d):c}
      ${e.order_numbers.length?r(s.orders,e.order_numbers.join(", ")):c}
      ${e.items.length?r(s.items,l`<ul>
              ${e.items.map(h=>l`<li>${h}</li>`)}
            </ul>`):c}
      ${u.length?r(s.returnSentBackFrom,l`<ul>
              ${u.map(h=>this._renderParcel(h))}
            </ul>`):c}
      ${e.emails.length?r(s.returnEmails,this._renderEmails(e)):c}
      ${e.restricted?c:r(s.returnId,e.id)}
    </dl>`}_parcels(e){let n=this.snapshot?.parcels??[];return e.parcel_ids.flatMap(r=>n.find(i=>i.id===r)??[])}_renderParcel(e){let n=k(e),r=e.delivered_undated?e.delivered_timeless&&Z(e.delivered_at,this.locale,we)||s.dateNotKnownInline:e.delivered_at?N(e.delivered_at,this.locale):"",i=[V(e.status),r].filter(Boolean).join(" \xB7 ");return e.restricted?l`<li>${n} · ${i}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-label=${p(s.showParcel,{name:n})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openParcel(e.id)}
      >
        ${n}</button
      > · ${i}
    </li>`}_renderEmails(e){let n=this.locale;return l`<ul class="emails">
      ${e.emails.map(r=>{let i=r.label.trim(),o=[r.time?N(r.time,n):"",$e(r.source)].filter(Boolean).join(" \xB7 ");return l`<li>
          ${i?l`<div>${i}</div>`:c}
          <div class="entry-meta">${o}</div>
        </li>`})}
    </ul>`}_renderActions(e,n){let r=this._busy?"true":"false",i=!e.restricted&&this.snapshot?.settings.user_is_admin===!0;if(this._mode==="remove"&&i)return l`<div class="dialog-actions">
        <button type="button" class="btn" data-cancel @click=${this._backToView}>
          ${s.cancel}
        </button>
        <button
          type="button"
          class="btn primary danger"
          aria-disabled=${r}
          @click=${this._remove}
        >
          ${s.removeReturn}
        </button>
      </div>`;let o=gs(e,n),a=_s(e,n);return!i&&!o&&!a?c:l`<div class="dialog-actions" role="group" aria-label=${s.actions}>
      ${i?l`<button type="button" class="btn danger" data-mode="remove" @click=${this._startRemove}>
            ${s.removeReturn}
          </button>`:c}
      <span class="spacer"></span>
      ${a?l`<button
            type="button"
            class="btn"
            aria-label=${p(s.undoPickedUpLabel,{title:oe(e)})}
            aria-disabled=${r}
            @click=${()=>this._markPickedUp(!1)}
          >
            ${s.undo}
          </button>`:c}
      ${o?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${r}
            @click=${()=>this._markPickedUp(!0)}
          >
            <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${s.markPickedUp}
          </button>`:c}
    </div>`}_markPickedUp(e){let n=this.hass,r=this._return;if(!n||!r)return;let i=e?"mark_return_picked_up":"undo_return_picked_up";this.runAction(()=>X(n,i,{return_id:r.id}))}_startRemove(){this._mode="remove",this._error=null,this.focusAfterRender("[data-cancel]")}_backToView(){this._mode="view",this._error=null,this.focusAfterRender('[data-mode="remove"]')}_remove(){let e=this.hass,n=this._return;!e||!n||this.runAction(()=>j(e,"return/remove",{return_id:n.id}),()=>this.closeDialog())}_openParcel(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(Jr,{detail:e})))}};F("parcels-return-dialog",Zn);function nn(t,e,n){let r=t.get(e);return r==="pending"||r!==void 0&&r===n}function rn(t,e,n){if(!e.size)return t;let r=t.filter(i=>!nn(e,i.id,n));return r.length===t.length?t:r}function Xn(t,e){let n=new Map(t);for(let r of e)n.set(r,"pending");return n}function Jn(t,e){let n=new Map(t);for(let r of e)n.delete(r);return n}function er(t,e,n,r){let i=new Map(t);for(let o of e)n&&r(o)?i.set(o,n):i.delete(o);return i}function ro(t,e){let n=null;for(let[r,i]of t)i!=="pending"&&i!==e&&(n??=new Map(t),n.delete(r));return n??t}function io(t,e){if(t<=0)return null;let n=t===1?s.aiQueueOne:p(s.aiQueueMany,{count:t});if(e===null)return n;let r=Math.max(1,Math.round(e/60));return r<120?p(s.aiQueueMinutes,{queue:n,minutes:r}):p(s.aiQueueHours,{queue:n,hours:Math.round(r/60)})}function tt(t,e,n){return t<=0?null:t===1?e:p(n,{count:t})}function so(t){let e=[tt(t.added,s.trustAddedOne,s.trustAddedMany),tt(t.rechecking,s.trustRecheckOne,s.trustRecheckMany),tt(t.kept,s.trustKeptOne,s.trustKeptMany)].filter(n=>n!==null);return e.length?p(s.trustDoneWith,{domain:t.domain,parts:e.join(", ")}):p(s.trustDone,{domain:t.domain})}var no=3;function Il(t){return t.length<2?t[0]??"":p(s.listAnd,{list:t.slice(0,-1).join(", "),last:t.at(-1)??""})}function oo(t){if(t.count<=0)return null;let e=t.count===1?s.unreadOne:p(s.unreadMany,{count:t.count});if(!t.senders.length)return`${e}.`;let n=t.senders.slice(0,no),r=t.unnamed===1?s.unreadUnknownOne:s.unreadUnknownMany,i=t.senders.length>no?[...n,s.unreadOthers]:t.unnamed>0?[...n,r]:n;return p(s.unreadFrom,{unread:e,senders:Il(i)})}function ao(t){let e=[tt(t.read,s.retryReadOne,s.retryReadMany),tt(t.failed,s.retryFailedOne,s.retryFailedMany),tt(t.gone,s.retryGoneOne,s.retryGoneMany)].filter(n=>n!==null);return e.length?p(s.retryDoneWith,{parts:e.join(", ")}):s.retryNothing}function lo(t){let e=[[s.checkHeaders,String(t.headers)]];return t.servers.length&&e.push([s.checkServers,t.servers.map(n=>n||s.checkNoServer).join(", ")]),t.originals>0&&e.push([s.checkOriginals,String(t.originals)]),t.used===null?(e.push([s.checkUsed,s.checkUsedNone]),e):(e.push([s.checkUsed,p(s.checkUsedHeader,{n:t.used+1})],["DKIM",t.dkim||s.checkNoResult],["DMARC",t.dmarc||s.checkNoResult],["SPF",t.spf||s.checkNoResult]),e)}function co(t){let e=t.subject.trim();return e||(t.removed?s.removedFromParcel:s.noSubject)}var sn="parcels-show-review";function uo(t=globalThis.window??null){if(!t)return!1;let e=new CustomEvent(sn,{cancelable:!0});return t.dispatchEvent(e),e.defaultPrevented}var on="parcels-review-done";function po(t,e=globalThis.window??null){if(!e)return!1;let n=t.parcels.length?[t,{...t,parcels:[]}]:[t];for(let r of n){let i=new CustomEvent(on,{detail:r,cancelable:!0});if(e.dispatchEvent(i),i.defaultPrevented)return!0}return!1}function ho(t){return t.review.length+t.merge_suggestions.length+(t.unread_emails.count>0?1:0)}var Nl="parcels/subscribe",mo=[2e3,1e4,3e4,6e4,3e5],an=new Map,Ml=0;function go(t,e){try{t(e)}catch(n){console.error(n)}}function fo(t,e){t.state=e;for(let n of[...t.listeners.values()])go(n,e)}function _o(t){try{t().catch(()=>{})}catch{}}function dn(t){t.retryTimer!==void 0&&(clearTimeout(t.retryTimer),t.retryTimer=void 0)}function ln(t){t.connection.removeEventListener("ready",t.onReady),t.connection.removeEventListener("disconnected",t.onDisconnected)}function Dl(t){dn(t);let e=mo[Math.min(t.retries,mo.length-1)]??3e5;t.retries+=1,t.retryTimer=setTimeout(()=>{t.retryTimer=void 0,tr(t)},e)}function tr(t){if(t.released||t.unsubscribe||t.pending||t.listeners.size===0)return;dn(t);let e=++t.attempt,n=t.epoch,r=()=>!t.released&&t.attempt===e;t.pending=!0;let i;try{i=t.connection.subscribeMessage(o=>{r()&&(t.retries=0,fo(t,{snapshot:Bs(o),error:null}))},{type:Nl},{resubscribe:!1})}catch(o){i=Promise.reject(o)}i.then(o=>{if(r()){t.pending=!1,t.unsubscribe=o;return}t.epoch===n&&_o(o),t.released&&t.attempt===e+1&&(t.pending=!1,ln(t))},o=>{r()?(t.pending=!1,fo(t,{snapshot:t.state.snapshot,error:re(o)}),Dl(t)):t.released&&t.attempt===e+1&&(t.pending=!1,ln(t))})}function Fl(t,e){if(!t.listeners.delete(e)||t.listeners.size>0)return;t.released=!0,t.attempt+=1,dn(t),an.get(t.connection)===t&&an.delete(t.connection);let n=t.unsubscribe;t.unsubscribe=null,n&&_o(n),t.pending||ln(t)}function Hl(t){let e={connection:t,listeners:new Map,state:{snapshot:null,error:null},epoch:0,attempt:0,unsubscribe:null,pending:!1,released:!1,retries:0,retryTimer:void 0,onReady:()=>{e.released||e.unsubscribe||(e.pending=!1,e.retries=0,tr(e))},onDisconnected:()=>{e.epoch+=1,e.attempt+=1,e.unsubscribe=null,e.pending=!1,dn(e),e.released&&ln(e)}};return e}function bo(t,e){let n=++Ml,r=an.get(t);r?(r.listeners.set(n,e),(r.state.snapshot||r.state.error)&&go(e,r.state)):(r=Hl(t),an.set(t,r),r.listeners.set(n,e),t.addEventListener("ready",r.onReady),t.addEventListener("disconnected",r.onDisconnected),tr(r));let i=r,o=!0;return()=>{o&&(o=!1,Fl(i,n))}}var cn=class{snapshot=null;error=null;_host;_connection=null;_unsubscribe=null;_hostConnected=!1;constructor(e){this._host=e,e.addController(this)}setConnection(e){e!==this._connection&&(this._release(),this._connection=e,this.snapshot=null,this.error=null,this._hostConnected&&this._subscribe(),this._host.requestUpdate())}hostConnected(){this._hostConnected=!0,this._subscribe()}hostDisconnected(){this._hostConnected=!1,this._release()}_subscribe(){!this._connection||this._unsubscribe||(this._unsubscribe=bo(this._connection,e=>{this.snapshot=e.snapshot??this.snapshot,this.error=e.error,this._host.requestUpdate()}))}_release(){let e=this._unsubscribe;this._unsubscribe=null,e?.()}};var gt=class extends ae{static properties={_actionError:{state:!0}};_snapshots=new cn(this);_hass=void 0;_hassKey=null;_locale=null;_localeKey="";constructor(){super(),this._actionError=null}get hass(){return this._hass}set hass(e){this._hass=e,this._snapshots.setConnection(e?.connection??null),this.toggleAttribute("dark",e?.themes?.darkMode===!0);let n=JSON.stringify([e?.language,e?.locale?.language,e?.locale?.time_format,e?.locale?.time_zone,e?.config?.time_zone,e?.user?.is_admin,e?.themes?.darkMode]);n!==this._hassKey&&(this._hassKey=n,this.requestUpdate()),this.hassChanged()}hassChanged(){}get snapshot(){return this._snapshots.snapshot}get locale(){let e=this._snapshots.snapshot?.settings.time_zone,n=`${this._hassKey??""}|${e??""}`;return(!this._locale||n!==this._localeKey)&&(this._locale=Ge(this._hass,e),this._localeKey=n),this._locale}async callService(e,n,r){let i=this._hass;if(!i)return!1;this._actionError=null;try{return await X(i,e,n),!0}catch(o){return this._actionError=p(r,{message:re(o)}),!1}}renderBanners(){let{snapshot:e,error:n}=this._snapshots;return!n&&!this._actionError?c:l`<div class="banners">
      ${n?l`<div class="alert ${e?"warning":"error"}" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              ${p(e?s.refreshError:s.loadError,{message:n})}
            </span>
          </div>`:c}
      ${this._actionError?l`<div class="alert error" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._actionError}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${s.dismissMessage}
              title=${s.dismissMessage}
              @click=${this._dismissActionError}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}renderLoading(){return this._snapshots.error?c:l`<p class="empty" role="status">${s.loading}</p>`}showActionError(e){this._actionError=e}keepFocus(e){this.updateComplete.then(()=>{!this.shadowRoot?.activeElement&&nt()&&e()?.focus()})}_dismissActionError(){this._actionError=null,this.keepFocus(()=>this.messageFocusTarget())}},Ee=class extends gt{static properties={_busyParcels:{state:!0},_filter:{state:!0},_announcement:{state:!0}};_focusedParcel=null;_focusedReturn=null;constructor(){super(),this._busyParcels=new Set,this._filter=tn(),this._announcement=""}setAppearance(e){e==="plain"?this.setAttribute("appearance","plain"):this.removeAttribute("appearance")}connectedCallback(){super.connectedCallback(),this._filter=tn(),window.addEventListener(en,this._onFilterEvent),window.addEventListener("storage",this._onStorage),window.addEventListener("location-changed",this._onLocationChanged),window.addEventListener("popstate",this._onLocationChanged),window.addEventListener(on,this._onReviewDone)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(en,this._onFilterEvent),window.removeEventListener("storage",this._onStorage),window.removeEventListener("location-changed",this._onLocationChanged),window.removeEventListener("popstate",this._onLocationChanged),window.removeEventListener(on,this._onReviewDone)}setFilter(e){this._filter=e,Js(e)}filterParcels(e,n){let r=this._filter;if(r==="all")return n;let i={today:e.settings.today,timeZone:e.settings.time_zone};return n.filter(o=>eo(o,r,i))}filterReturns(e,n){let r=this._filter;if(r==="all")return n;let i={today:e.settings.today};return n.filter(o=>to(o,r,i))}_candidates=null;possiblyFor(e){let n=this.snapshot;if(!n)return null;this._candidates?.snapshot!==n&&(this._candidates={snapshot:n,map:Vi(n.merge_suggestions)});let r=this._candidates.map,i=new Set(e.map(a=>a.id)),o=new Map;for(let a of e)for(let d of r.get(a.id)??[])i.has(d.id)||o.set(d.id,d);return o.size?us([...o.values()]):null}_onFilterEvent=e=>{let n=e.detail;Qn(n)&&(this._filter=n)};_onStorage=e=>{(e.key===null||e.key===Jt)&&(this._filter=tn())};_onLocationChanged=()=>{this._openLinked()};_openLinked(){let e=this.snapshot;if(!e||!this.isConnected)return;let{pathname:n,search:r,hash:i}=window.location,o=Ns(r);if(o===r)return;window.history.replaceState(window.history.state,"",`${n}${o}${i}`);let a=Is(r);if(a?.kind==="parcel"){let d=e.parcels.find(u=>u.id===a.id);d&&this.openDetails(d,null)}else if(a?.kind==="return"){let d=e.returns.find(u=>u.id===a.id);d&&this.openReturn(d,null)}}willUpdate(e){super.willUpdate(e);let n=this.shadowRoot?.activeElement,r=n instanceof HTMLElement?n.closest(".chip"):null,i=n instanceof HTMLElement?n.closest("[data-not-mine]"):null;this._focusedParcel=r?.dataset.parcelId??i?.dataset.notMine??null,this._focusedReturn=r?.dataset.returnId??null}updated(e){super.updated(e),this._restoreFocus(),this._openLinked()}_restoreFocus(){let e=this._focusedParcel,n=this._focusedReturn;if(this._focusedParcel=null,this._focusedReturn=null,this.shadowRoot?.activeElement||!nt())return;let r=e!==null?qt(e):n!==null?jn(n):null;r&&this.renderRoot.querySelector(r)?.focus()}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback], button.chip-main")}messageFocusTarget(){return this.renderRoot.querySelector("h2.title")??this.focusFallback()}_onReviewDone=e=>{let n=e.detail;if(e.defaultPrevented||this.hidden||!this.isConnected||!this.snapshot||!n)return;let r=null;if(n.parcels.length){for(let i of n.parcels)if(r=this.renderRoot.querySelector(qt(i)),r)break}else r=this.renderRoot.querySelector("h2.title")??this.focusFallback();r&&(r.focus(),this.shadowRoot?.activeElement===r&&(e.preventDefault(),n.message&&this.announce(n.message)))};announce(e){this._announcement="",this.updateComplete.then(()=>{this._announcement=e})}renderAnnouncement(){return l`<div class="sr-only" role="status">${this._announcement}</div>`}openDetails=(e,n,r={})=>{this.renderRoot.querySelector("parcels-details-dialog")?.open(e.id,()=>{(n?.isConnected?n:this.renderRoot.querySelector(qt(e.id))??this.focusFallback())?.focus()},r)};addNumber=(e,n)=>{this.openDetails(e,n,{mode:"number"})};openReturn=(e,n)=>{this.renderRoot.querySelector("parcels-return-dialog")?.open(e.id,()=>{(n?.isConnected?n:this.renderRoot.querySelector(jn(e.id))??this.focusFallback())?.focus()})};undoMerge=e=>{this._parcelAction(e.id,"undo_merge",{parcel_id:e.id},s.undoFailed)};keepMerge=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_merge:!0},s.keepFailed)};undoInferred=e=>{this._parcelAction(e.id,"undo_delivery",{parcel_id:e.id},s.undoInferredFailed)};keepInferred=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_delivery:!0},s.keepInferredFailed)};renderDetailsDialog(){return l`<parcels-details-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-return=${this._onOpenReturn}
    ></parcels-details-dialog>`}renderReturnDialog(){return l`<parcels-return-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-parcel=${this._onOpenParcel}
    ></parcels-return-dialog>`}_opener(){let e=this.shadowRoot?.activeElement;return e instanceof HTMLElement?e:this.focusFallback()}_onOpenParcel(e){let n=this.snapshot?.parcels.find(i=>i.id===e.detail),r=this._opener();n&&r&&this.openDetails(n,r)}_onOpenReturn(e){let n=this.snapshot?.returns.find(i=>i.id===e.detail),r=this._opener();n&&r&&this.openReturn(n,r)}async _parcelAction(e,n,r,i){if(!this._busyParcels.has(e)){this._busyParcels=new Set([...this._busyParcels,e]);try{await this.callService(n,r,i)}finally{let o=new Set(this._busyParcels);o.delete(e),this._busyParcels=o}}}_onDialogError(e){this.showActionError(e.detail)}};function nt(){let t=document.activeElement;return!t||t===document.body}function un(t){if(typeof t!="object"||t===null||Array.isArray(t))throw new Error(s.configInvalid);return t}function pn(t){let e=t.title;if(e!=null){if(typeof e!="string")throw new Error(s.configTitle);return e.trim()}}function hn(t){return typeof t.type=="string"?t.type:""}function vo(t){let e=t.appearance??"card";if(e!=="card"&&e!=="plain")throw new Error(s.configAppearance);return e}function nr(t){let e=un(t),n=e.show_archived??!0;if(typeof n!="boolean")throw new Error(s.configShowArchived);return{type:hn(e),title:pn(e),show_archived:n}}function rr(t){let e=un(t);return{type:hn(e),title:pn(e),appearance:vo(e)}}function ir(t){let e=un(t);return{type:hn(e),title:pn(e)}}var Ul=/^person\.[a-z0-9_]+$/;function sr(t){let e=un(t),n=e.person??null;if(n!==null&&(typeof n!="string"||!Ul.test(n)))throw new Error(s.configPerson);let r=e.hide_when_empty??!0;if(typeof r!="boolean")throw new Error(s.configHideWhenEmpty);return{type:hn(e),title:pn(e),person:n,hide_when_empty:r,appearance:vo(e)}}function Ce(t,e){return t===void 0?e:t||null}var zl=600,Bl=616,Wl={weekday:"short"},jl={day:"numeric"},Kl={weekday:"long",day:"numeric",month:"long"},Gl={weekday:"long",day:"numeric",month:"short"},or=class extends Ee{static properties={_config:{state:!0},_weekOffset:{state:!0},_narrow:{state:!0},_refreshing:{state:!0}};static styles=[H,Ke,R`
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
    `];_resizeObserver=null;_resizeFrame=0;_layoutCache=null;_attentionCache=null;constructor(){super(),this._config=nr({}),this._weekOffset=0,this._narrow=!1,this._refreshing=!1}static getStubConfig(){return{}}setConfig(e){this._config=nr(e)}getCardSize(){let e=this._layout();if(!e)return 4;if(this._narrow){let n=e.perDay.reduce((i,o)=>i+o.length,0);return 9+(e.items.some(Re)?1:0)+n}return 3+Math.max(1,e.lanes)}getGridOptions(){return{columns:"full",rows:"auto",min_columns:6}}connectedCallback(){super.connectedCallback(),typeof ResizeObserver<"u"&&(this._resizeObserver??=new ResizeObserver(e=>{let n=e[e.length-1]?.contentRect.width??0;cancelAnimationFrame(this._resizeFrame),this._resizeFrame=requestAnimationFrame(()=>this._measure(n))}),this._resizeObserver.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._resizeObserver?.disconnect(),cancelAnimationFrame(this._resizeFrame)}firstUpdated(e){super.firstUpdated(e),this._measure(this.getBoundingClientRect().width)}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback]")}_measure(e){e<=0||(e<zl?this._narrow=!0:e>=Bl&&(this._narrow=!1))}_monday(e){return J(me(e.settings.today),7*this._weekOffset)}_layout(){let e=this.snapshot;if(!e)return null;let n=this._monday(e),r=this._config.show_archived,i=this._filter,o=this._layoutCache;if(o&&o.snapshot===e&&o.monday===n&&o.showArchived===r&&o.filter===i)return o.layout;let a=$s(this.filterParcels(e,e.parcels),n,{today:e.settings.today,timeZone:e.settings.time_zone},{showArchived:r},this.filterReturns(e,e.returns));return this._layoutCache={snapshot:e,monday:n,showArchived:r,filter:i,layout:a},a}render(){let e=this.snapshot,n=this._layout(),r=Ce(this._config.title,s.defaultWeekTitle),i=n?P(n.start,n.end,this.locale,hi):"";return l`<ha-card>
        <div class="header">
          <div class="heading">
            ${r?l`<h2 class="title" tabindex="-1">${r}</h2>`:c}
            ${i?l`<p class="range" aria-live="polite">${i}</p>`:c}
            ${e?this._renderAttention(e):c}
          </div>
          <div class="controls">
            <div class="nav" role="group" aria-label=${s.weekNavigation}>
              <button
                type="button"
                class="icon-btn"
                aria-label=${s.previousWeek}
                title=${s.previousWeek}
                @click=${this._previousWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-left" aria-hidden="true"></ha-icon>
              </button>
              <button type="button" class="btn" title=${s.goToToday} @click=${this._thisWeek}>
                ${s.today}
              </button>
              <button
                type="button"
                class="icon-btn"
                aria-label=${s.nextWeek}
                title=${s.nextWeek}
                @click=${this._nextWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-right" aria-hidden="true"></ha-icon>
              </button>
            </div>
            <button
              type="button"
              class="icon-btn"
              aria-label=${s.refresh}
              title=${s.refresh}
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
              aria-label=${s.calendarFeed}
              title=${s.calendarFeed}
              aria-haspopup="dialog"
              data-calendar-feed
              @click=${this._openFeed}
            >
              <ha-icon icon="mdi:calendar-export" aria-hidden="true"></ha-icon>
            </button>
            <button type="button" class="btn" data-focus-fallback @click=${this._openAdd}>
              <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>${s.addParcel}
            </button>
          </div>
        </div>
        ${this._renderFilters()} ${this.renderBanners()}
        ${e&&n?l`${this._narrow?this._renderStacked(e,n,i):this._renderGrid(e,n,i)}${this._renderLater(e,n)}${this._renderNotMine(e,n)}`:l`<div class="content">${this.renderLoading()}</div>`}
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
      ></parcels-feed-dialog>`}_renderAttention(e){let n=this._attentionCount(e),r=e.settings.user_is_admin?ho(e):e.merge_suggestions.length;if(n===0&&r===0)return c;let i=n?l`<button
          type="button"
          class="link-btn attention-link"
          title=${s.attentionLabel}
          @click=${this._showAttention}
        >
          ${n===1?s.attentionOne:p(s.attentionMany,{count:n})}
        </button>`:c,o=r?l`<button
          type="button"
          class="link-btn"
          title=${s.attentionReviewLabel}
          @click=${this._showReview}
        >
          ${r===1?s.attentionReviewOne:p(s.attentionReview,{count:r})}
        </button>`:c,a=n&&r?l`<span aria-hidden="true"> · </span>`:c;return l`<p class="attention">${i}${a}${o}</p>`}_attentionCount(e){let n=this._attentionCache;if(n&&n.snapshot===e)return n.count;let r={today:e.settings.today,timeZone:e.settings.time_zone},i=Ss(e.parcels,r);return this._attentionCache={snapshot:e,count:i},i}_showAttention(){this.setFilter("attention"),this._thisWeek(),this._focusAttention()}_focusAttention(){this.updateComplete.then(()=>{let e=this.renderRoot.querySelector(".chip.attention");e?.scrollIntoView?.({block:"nearest"}),e?.querySelector("button.chip-main")?.focus({preventScroll:!0})})}_renderLater(e,n){if(this._filter!=="attention")return c;let r={today:e.settings.today,timeZone:e.settings.time_zone},i=Ts(e.parcels,n.end,r);if(!i)return c;let{count:o,first:a}=i,d=G(me(e.settings.today),me(a))/7;return l`<p class="later">
      <button
        type="button"
        class="link-btn"
        title=${s.attentionLaterLabel}
        @click=${()=>this._showWeek(d)}
      >
        ${o===1?s.attentionLaterOne:p(s.attentionLater,{count:o})}
      </button>
    </p>`}_renderNotMine(e,n){let r={today:e.settings.today,timeZone:e.settings.time_zone},i=xs(e.parcels,n.start,r);return i.length?l`<p class="later not-mine">
      ${s.notMineLine}
      ${B(i,o=>o.id,(o,a)=>{let d=k(o);return l`${a?l`<span aria-hidden="true"> · </span>`:c}<button
              type="button"
              class="link-btn"
              title=${s.notMineOpenTitle}
              aria-label=${p(s.notMineOpenLabel,{title:d})}
              data-not-mine=${o.id}
              @click=${u=>this.openDetails(o,u.currentTarget)}
            >
              ${d}
            </button>`})}
    </p>`:c}_showWeek(e){this._weekOffset=e,this._focusAttention()}_showReview(){uo()||this.showActionError(s.reviewCardMissing)}_renderGrid(e,n,r){let i=this.locale,o=e.settings.today,a=n.items.length===0,u={"grid-template-columns":n.busy.map(h=>h||a?"minmax(0, 1fr)":"minmax(0, 0.6fr)").join(" "),"grid-template-rows":`auto repeat(${Math.max(1,n.lanes)}, auto)`};return l`<div
      class="grid"
      role="group"
      aria-label=${p(s.weekOf,{range:r})}
      style=${Q(u)}
    >
      ${n.days.map((h,g)=>l`<div
            class="day-bg ${h===o?"today":""}"
            style=${Q({"grid-column":String(g+1)})}
            aria-hidden="true"
          ></div>`)}
      ${n.days.map((h,g)=>l`<div
            class="day-head ${h===o?"today":""}"
            style=${Q({"grid-column":String(g+1)})}
            aria-current=${h===o?"date":c}
          >
            <span class="dow" aria-hidden="true">${T(h,i,Wl)}</span>
            <span class="dom" aria-hidden="true">${T(h,i,jl)}</span>
            <span class="sr-only">${T(h,i,Kl)}</span>
          </div>`)}
      ${a?l`<p class="week-empty">${this._emptyText()}</p>`:c}
      ${B(n.items,Kt,h=>this._chip(h,!1,{"grid-column":`${h.startCol+1} / ${h.endCol+2}`,"grid-row":String(h.lane+2)}))}
    </div>`}_renderStacked(e,n,r){let i=this.locale,o=e.settings.today,a=this._filter!=="all"&&n.items.length===0;return l`${a?l`<p class="week-empty stacked">${this._emptyText()}</p>`:c}
      <ol class="days" aria-label=${p(s.weekOf,{range:r})}>
      ${n.days.map((d,u)=>{let h=n.perDay[u]??[],g=h.filter(Re),m=g.length?h.filter(_=>!Re(_)):h,f=d===o;return l`${g.length?this._renderLateGroup(g,u):c}<li
          class="day ${m.length?"":"compact"} ${f?"today":""}"
          aria-current=${f?"date":c}
        >
          <p class="day-label">
            ${T(d,i,Gl)}${f?l`<span class="badge info">${s.todayTag}</span>`:c}
          </p>
          ${m.length?l`<ul class="day-chips">
                ${B(m,Kt,_=>l`<li>${this._chip(_,!0,void 0,u)}</li>`)}
              </ul>`:l`<span class="muted">${s.noDeliveriesThisDay}</span>`}
        </li>`})}
    </ol>`}_renderLateGroup(e,n){return l`<li class="day late-group">
      <p class="day-label">${s.lateGroup}</p>
      <ul class="day-chips">
        ${B(e,Kt,r=>l`<li>${this._chip(r,!0,void 0,n)}</li>`)}
      </ul>
    </li>`}_chip(e,n,r,i){if(e.type==="return")return Vt(e.ret,{locale:this.locale,today:this.snapshot?.settings.today??"",position:r,onOpen:this.openReturn});let o=e.continuesBefore&&(!n||i===e.startCol),a=e.continuesAfter&&(!n||i===e.endCol);return Je(e.parcel,{locale:this.locale,placement:e.placement,continuesBefore:o,continuesAfter:a,showRange:n,members:e.members,possibly:this.possiblyFor(e.members),busy:e.members.some(d=>this._busyParcels.has(d.id)),position:r,onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}_renderFilters(){return l`<div class="filters" role="group" aria-label=${s.filterLabel}>
      ${Yn.map(e=>l`<button
            type="button"
            class="filter-btn"
            aria-pressed=${this._filter===e?"true":"false"}
            title=${Zs[e]??c}
            @click=${()=>this.setFilter(e)}
          >
            ${Xt[e]}
          </button>`)}
    </div>`}_emptyText(){return this._filter==="all"?s.noDeliveriesThisWeek:s.filterEmptyWeek}_previousWeek(){this._weekOffset-=1}_nextWeek(){this._weekOffset+=1}_thisWeek(){this._weekOffset=0}async _refresh(){if(!this._refreshing){this._refreshing=!0;try{await this.callService("refresh",{},s.refreshFailed)}finally{this._refreshing=!1}}}_openAdd(e){let n=e.currentTarget;this.renderRoot.querySelector("parcels-add-dialog")?.open(()=>{n.isConnected&&n.focus()})}_openFeed(e){let n=e.currentTarget;this.renderRoot.querySelector("parcels-feed-dialog")?.open(()=>{n.isConnected&&n.focus()})}_onAddError(e){this.showActionError(e.detail)}};F("parcels-week-card",or);ve("parcels-week-card",s.weekCardName,s.weekCardDescription);var ar=class extends Ee{static properties={_config:{state:!0}};static styles=[H,Ke,Nt,R`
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
    `];_listCache=null;constructor(){super(),this._config=rr({})}static getStubConfig(){return{}}setConfig(e){this._config=rr(e),this.setAppearance(this._config.appearance)}getCardSize(){let e=this._list()?.boxes;return e?1+Math.max(1,e.length):3}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}focusFallback(){return this.renderRoot.querySelector("button.chip-main")??this.renderRoot.querySelector(".content")}_list(){let e=this.snapshot;if(!e)return null;let n=this._filter,r=this._listCache;if(r?.snapshot===e&&r.filter===n)return r;let i=Bi(e.parcels),o=this.filterParcels(e,i);return this._listCache={snapshot:e,filter:n,boxes:zt(o),hidden:i.length-o.length},this._listCache}render(){let e=this._list(),n=Ce(this._config.title,s.defaultListTitle);return l`<ha-card>
        ${n?l`<div class="header"><h2 class="title" tabindex="-1">${n}</h2></div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderList(e.boxes,e.hidden):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderFilterNote(e){return e===0||this._filter==="all"?c:l`<p class="filter-note">
      ${p(s.filterNote,{filter:Xt[this._filter]})} ·
      <button type="button" class="link-btn" @click=${this._showAll}>${s.filterShowAll}</button>
    </p>`}_showAll=()=>{this.setFilter("all")};_renderList(e,n){if(!e.length)return l`${this._renderFilterNote(n)}
        <p class="empty">${n>0?s.noUndatedMatch:s.noUndatedParcels}</p>`;let r=this.locale;return l`${this._renderFilterNote(n)}
      <ul class="list">
      ${B(e,i=>i.parcel.id,({parcel:i,members:o})=>l`<li>
            ${Je(i,{locale:r,showStatus:!0,showEstimate:!0,statusIcon:this._config.appearance==="plain",members:o,possibly:this.possiblyFor(o),busy:o.some(a=>this._busyParcels.has(a.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
          </li>`)}
    </ul>`}};F("parcels-list-card",ar);ve("parcels-list-card",s.listCardName,s.listCardDescription);function yo(t,e){return e===null||t.length===0||t.includes(e)}function wo(t){return t.window_start??t.window_end??"~"}function Pe(t,e){return t<e?-1:t>e?1:0}function ql(t,e){return+(e.placement.kind==="late")-+(t.placement.kind==="late")||Pe(wo(t.parcel),wo(e.parcel))||Pe(k(t.parcel).toLowerCase(),k(e.parcel).toLowerCase())||Pe(t.parcel.id,e.parcel.id)}function Vl(t,e,n){if(!te(t)||t.status==="ready_for_pickup")return null;let r=M(t),i=I(t.status_time,n),o=t.status==="attempted"?t.next_attempt:null,a={parcel:t,from:null,windowStart:null,windowEnd:null,attempt:!1,more:0};if(o&&(!r||!i||v(r.end,i)<=0))return v(o,e)>0?{...a,day:o,attempt:!0}:null;if(!r||v(r.end,e)<=0)return null;let d=r.start===r.end;return{...a,day:r.end,from:d?null:r.start,windowStart:d?t.window_start:null,windowEnd:d?t.window_end:null}}function Yl(t,e,n){let r=t.map(a=>Vl(a,e,n)).filter(a=>a!==null).sort((a,d)=>v(a.day,d.day)||Pe(a.windowStart??a.windowEnd??"~",d.windowStart??d.windowEnd??"~")||Pe(k(a.parcel).toLowerCase(),k(d.parcel).toLowerCase())||Pe(a.parcel.id,d.parcel.id)),i=r[0];if(!i)return null;let o=new Set(r.filter(a=>a.day===i.day).map(a=>a.parcel.shipment_group??a.parcel.id));return{...i,more:o.size-1}}function ko(t,e){return t!==null&&v(t.from,e)<=0&&v(t.to,e)>=0}function $o(t,e){let{today:n,time_zone:r}=t.settings,i={today:n,timeZone:r},o=t.parcels.filter(m=>!m.archived&&yo(m.owners,e)),a=new Map,d=[],u=[];for(let m of o){let f=m.status==="out_for_delivery"&&I(m.status_time,r)===n,_=fe(m,i);f&&!ko(_,n)&&(_={kind:"eta",from:n,to:n}),ko(_,n)&&(f||_.kind!=="eta"||_.to===n)?(a.set(m.id,_),d.push(m)):u.push(m)}let h=zt(d).map(m=>({...m,placement:a.get(m.parcel.id)})).sort(ql),g=t.returns.filter(m=>!m.archived&&m.day===n&&yo(m.owners,e)).sort((m,f)=>Pe(oe(m).toLowerCase(),oe(f).toLowerCase())||Pe(m.id,f.id));return{boxes:h,returns:g,next:Yl(u,n,r)}}function lr(t){return t.boxes.length===0&&t.returns.length===0&&t.next===null}function xo(t,e){return t===J(e,1)}var Ql="card-visibility-changed",dr=class extends Ee{static properties={_config:{state:!0},preview:{type:Boolean},editMode:{type:Boolean}};static styles=[H,Ke,Nt,R`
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
    `];connectedWhileHidden=!0;_viewCache=null;constructor(){super(),this._config=sr({}),this.preview=!1,this.editMode=!1}static getStubConfig(){return{}}setConfig(e){this._config=sr(e),this.setAppearance(this._config.appearance)}getCardSize(){if(this._shouldHide())return 0;let e=this._view();return e?1+Math.max(1,e.boxes.length+e.returns.length)+(e.next?1:0):2}getGridOptions(){return{columns:12,rows:"auto",min_columns:3}}_view(){let e=this.snapshot;if(!e)return null;let n=this._config.person,r=this._viewCache;if(r?.snapshot===e&&r.person===n)return r.view;let i=$o(e,n);return this._viewCache={snapshot:e,person:n,view:i},i}_settingUp(){if(this.preview||this.editMode)return!0;let e=this.parentNode;return(e?.host??e)?.localName!=="hui-card"}_shouldHide(){if(!this._config.hide_when_empty||this._settingUp())return!1;let e=this._view();return e?lr(e):this._snapshots.error===null}connectedCallback(){super.connectedCallback(),this.requestUpdate()}updated(e){super.updated(e),this._syncHidden()}_syncHidden(){let e=this._shouldHide();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent(Ql,{bubbles:!0,composed:!0,detail:{value:!e}})))}render(){if(this._shouldHide())return c;let e=this._view(),n=Ce(this._config.title,s.defaultTodayTitle);return l`<ha-card>
        ${n?l`<div class="header">
                <h2 class="title" tabindex="-1">${n}</h2>
              </div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderView(e):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderView(e){let r=this.snapshot.settings.today,i=this.locale,o=e.boxes.length===0&&e.returns.length===0,a=this._settingUp();return l`${o?l`<p class="empty">${s.todayNothing}</p>`:l`<ul class="list">
            ${B(e.boxes,d=>d.parcel.id,({parcel:d,members:u,placement:h})=>l`<li>
                  ${Je(d,{locale:i,placement:h,showStatus:!0,statusIcon:this._config.appearance==="plain",members:u,possibly:this.possiblyFor(u),busy:u.some(g=>this._busyParcels.has(g.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
                </li>`)}
            ${B(e.returns,d=>d.id,d=>l`<li>${Vt(d,{locale:i,today:r,onOpen:this.openReturn})}</li>`)}
          </ul>`}
    ${e.next?this._renderNext(e.next,r):c}
    ${a&&this._config.hide_when_empty&&lr(e)?l`<p class="note">${s.todayHiddenNote}</p>`:c}`}_renderNext(e,n){let r=this.locale,i=e.from?P(e.from,e.day,r):xo(e.day,n)?s.tomorrow:T(e.day,r),o=q(e.windowStart,e.windowEnd,r);o&&(i=`${i} ${o}`),e.attempt&&(i=`${i} \xB7 ${s.nextAttempt}`);let a=k(e.parcel),d=e.parcel;return l`<p class="next">
      <span class="next-label">${s.todayNext}</span>
      ${d.restricted?l`<span class="next-title">${a}</span>`:l`<button
              type="button"
              class="link-btn next-title"
              aria-haspopup="dialog"
              data-next=${d.id}
              @click=${u=>this.openDetails(d,u.currentTarget)}
            >
              ${a}
            </button>`}
      <span class="next-when">· ${i}</span>
      ${e.more?l`<span class="next-more">${p(s.todayNextMore,{count:e.more})}</span>`:c}
    </p>`}};F("parcels-today-card",dr);ve("parcels-today-card",s.todayCardName,s.todayCardDescription);var ge="unread-emails";function _t(t){return`ignored-sender:${t}`}function mn(t){return t.sender_org||t.sender_domain||t.sender}function Zl(t){let e=t.suggestion;return e?t.fill?!0:e.carrier&&!Object.hasOwn(he,e.carrier)?!1:e.kind==="customer_return"||e.tracking_numbers.length>0||e.order_numbers.length>0||!!e.amazon_shipment_id||!!e.reference:!1}var rt=["review","filtered"],Xl=new Set(["not_parcel","unknown"]),Jl={weekday:"short",day:"numeric",month:"short"};function So(t){return C(t.received??t.created)??-1/0}function To(t){return[...t].sort((e,n)=>So(n)-So(e)||(e.id<n.id?-1:e.id>n.id?1:0))}function ed(t){return[...t].sort((e,n)=>(n.day??"").localeCompare(e.day??"")||(e.id<n.id?-1:e.id>n.id?1:0))}function cr(t,e){if(!t.has(e))return t;let n=new Map(t);return n.delete(e),n}function td(t,e){let n=typeof t=="object"&&t!==null?t.parcel_id:void 0;return typeof n=="string"?[n]:e}var ur=class extends gt{static properties={_config:{state:!0},_tab:{state:!0},_editing:{state:!0},_editForm:{state:!0},_editProblem:{state:!0},_busyItems:{state:!0},_itemErrors:{state:!0},_hidden:{state:!0},_confirmClearAll:{state:!0},_confirmTrust:{state:!0},_confirmIgnore:{state:!0},_status:{state:!0},_handingOff:{state:!0},_staying:{state:!0}};static styles=[H,R`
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
    `];connectedWhileHidden=!0;_focusedItem=null;_listCache=null;_visibleCache=null;_clearingAll=!1;_decision=null;_handOffPending=!1;constructor(){super(),this._config=ir({}),this._tab="review",this._editing=null,this._editForm=Tn(null),this._editProblem=null,this._busyItems=new Set,this._itemErrors=new Map,this._hidden=new Map,this._confirmClearAll=!1,this._confirmTrust=null,this._confirmIgnore=null,this._status=null,this._handingOff=!1,this._staying=!1}static getStubConfig(){return{}}setConfig(e){this._config=ir(e)}getCardSize(){if(!this._visible())return 0;let e=this._visibleLists();if(!e)return 3;let n=this._shownTab(),r=n==="review"?e.review.length+e.suggestions.length+(this._unreadEmails()?1:0):e.filtered.length,i=n==="filtered"?this._ignoredSenders().length:0;return 2+2*Math.max(1,r)+(i?2+i:0)}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}hassChanged(){this._syncVisibility()}connectedCallback(){super.connectedCallback(),window.addEventListener(sn,this._onShowReview)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(sn,this._onShowReview)}_onShowReview=e=>{e.defaultPrevented||!this._visible()||(e.preventDefault(),this._tab="review",this.scrollIntoView?.({block:"start"}),this.updateComplete.then(()=>this.renderRoot.querySelector("#tab-review, #panel-review")?.focus({preventScroll:!0})))};_admin(){let e=this.snapshot;return e?e.settings.user_is_admin:this.hass?.user?.is_admin===!0}_hasContent(){let e=this.snapshot;return this._admin()||e!==null&&(e.merge_suggestions.length>0||this._actionError!==null||this._status!==null)}_visible(){return this._handingOff||this._staying||this._hasContent()}_shownTab(){return this._admin()?this._tab:"review"}_syncVisibility(){let e=!this._visible();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent("card-visibility-changed",{bubbles:!0,composed:!0,detail:{value:!e}})))}_lists(){let e=this.snapshot;return e?(this._listCache?.snapshot!==e&&(this._listCache={snapshot:e,review:To(e.review),suggestions:ed(e.merge_suggestions),filtered:To(e.filtered)}),this._listCache):null}_visibleLists(){let e=this._lists();if(!e)return null;let n=this._hidden;if(this._visibleCache?.lists!==e||this._visibleCache.hidden!==n){let r=this.snapshot;this._visibleCache={lists:e,hidden:n,visible:{review:rn(e.review,n,r),suggestions:rn(e.suggestions,n,r),filtered:rn(e.filtered,n,r)}}}return this._visibleCache.visible}_unreadEmails(){let e=this.snapshot;return e&&e.unread_emails.count>0&&!nn(this._hidden,ge,e)?e.unread_emails:null}_ignoredSenders(){let e=this.snapshot;if(!e?.ignored_senders.length)return[];let n=this._hidden;return n.size?e.ignored_senders.filter(r=>!nn(n,_t(r.domain),e)):e.ignored_senders}_listed(e){if(e===ge)return(this.snapshot?.unread_emails.count??0)>0;if(this.snapshot?.ignored_senders.some(r=>_t(r.domain)===e))return!0;let n=this._lists();return n?[...n.review,...n.suggestions,...n.filtered].some(r=>r.id===e):!1}willUpdate(e){super.willUpdate(e);let n=this.shadowRoot?.activeElement,r=n instanceof HTMLElement?n.closest("[data-item-id]"):null;if(r){let o=[...this.renderRoot.querySelectorAll("[data-item-id]")].filter(a=>!a.closest("[hidden]"));this._focusedItem={id:r.dataset.itemId??"",index:o.indexOf(r)}}else this._focusedItem=null;this._hidden=ro(this._hidden,this.snapshot),this._confirmClearAll&&!this._visibleLists()?.filtered.length&&(this._confirmClearAll=!1,n instanceof HTMLElement&&n.closest(".confirm")&&this._focusAfterUpdate("#panel-filtered"));let i=this._lists();if(i){let o=new Set([...i.review,...i.suggestions,...i.filtered].map(a=>a.id));this._listed(ge)&&o.add(ge);for(let a of this.snapshot?.ignored_senders??[])o.add(_t(a.domain));this._editing!==null&&!o.has(this._editing)&&(this._editing=null,this._editProblem=null);for(let a of this._itemErrors.keys())o.has(a)||(this._itemErrors=cr(this._itemErrors,a))}this._staying&&this.snapshot?.merge_suggestions.length&&(this._staying=!1),this._settleDecision(),this._startsHandOff()&&(this._handingOff=!0,this._handOffPending=!0)}updated(e){super.updated(e),this._syncVisibility(),this._handOffPending&&(this._handOffPending=!1,this._handOff());let n=this._focusedItem;if(this._focusedItem=null,!n||this.shadowRoot?.activeElement||!nt())return;let r=this._shownTab(),o=[...this.renderRoot.querySelector(`#panel-${r}`)?.querySelectorAll("[data-item-id]")??[]];(o.find(d=>d.dataset.itemId===n.id)??o[Math.min(Math.max(n.index,0),o.length-1)]??this.renderRoot.querySelector(`#tab-${r}, #panel-${r}`))?.focus()}render(){if(!this._visible())return c;let e=this._visibleLists(),n=Ce(this._config.title,s.defaultReviewTitle);return l`<ha-card>
      ${n?l`<div class="header"><h2 class="title">${n}</h2></div>`:c}
      ${this.renderBanners()}
      ${e?this._renderLists(e):l`<div class="content">${this.renderLoading()}</div>`}
    </ha-card>`}_renderLists(e){let n=this._renderReviewList(e.review,e.suggestions);return this._admin()?l`${this._renderTabs(e.review.length+e.suggestions.length+(this._unreadEmails()?1:0),e.filtered.length)}
      <div
        class="panel"
        role="tabpanel"
        id="panel-review"
        aria-labelledby="tab-review"
        tabindex="0"
        ?hidden=${this._tab!=="review"}
      >
        ${n}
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
        aria-label=${s.tabReview}
        tabindex="0"
      >
        ${n}
      </div>`}_renderTabs(e,n){let r=i=>p(s.tabCount,{label:i==="review"?s.tabReview:s.tabFiltered,count:i==="review"?e:n});return l`<div
      class="tabs"
      role="tablist"
      aria-label=${s.reviewTabs}
      @keydown=${this._onTabKeyDown}
    >
      ${rt.map(i=>{let o=this._tab===i;return l`<button
          type="button"
          class="tab"
          role="tab"
          id="tab-${i}"
          data-tab=${i}
          aria-selected=${o?"true":"false"}
          aria-controls="panel-${i}"
          tabindex=${o?"0":"-1"}
          @click=${this._onTabClick}
        >
          ${r(i)}
        </button>`})}
    </div>`}_renderReviewList(e,n){let r=this.snapshot?.settings,i=r?io(r.ai_queue,r.ai_queue_seconds):null,o=i?l`<p class="hint queue-hint">${i}</p>`:c,a=this._renderStatus("review"),d=this._unreadEmails();return!e.length&&!n.length&&!d?l`${a}${o}<p class="empty">${s.emptyReview}</p>`:l`${a}${o}<div class="items">
      ${d?this._renderUnreadEmails(d):c}
      ${B(n,u=>u.id,(u,h)=>this._renderMergeSuggestion(u,h))}
      ${B(e,u=>u.id,(u,h)=>this._renderReviewItem(u,h))}
    </div>`}_renderUnreadEmails(e){let n=this._busyItems.has(ge)?"true":"false",r=e.newest?N(e.newest,this.locale):"";return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${ge}
      aria-labelledby="unread-emails-title"
      aria-busy=${n}
    >
      <h3 class="subject" id="unread-emails-title">${oo(e)}</h3>
      ${r?l`<p class="meta">
            ${p(e.count===1?s.receivedOn:s.unreadNewest,{date:r})}
          </p>`:c}
      <p class="hint">${s.unreadHint}</p>
      ${this._renderError(ge)}
      <div class="row-actions">
        <button
          type="button"
          class="btn primary"
          title=${s.unreadRetryHint}
          aria-disabled=${n}
          @click=${this._retryUnread}
        >
          ${s.retry}
        </button>
        <button
          type="button"
          class="btn"
          title=${s.unreadDismissHint}
          aria-disabled=${n}
          @click=${this._dismissUnread}
        >
          ${s.dismiss}
        </button>
      </div>
    </article>`}_renderMergeSuggestion(e,n){let r=this.locale,o=this._busyItems.has(e.id)?"true":"false",a=`suggestion-subject-${n}`,d=ht(e.parcel,r),u=Ht(e.reason),h=this.snapshot?.settings,g=h?[...e.candidates].sort(Nn(e.parcel,{today:h.today,timeZone:h.time_zone})):e.candidates;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${a}
      aria-busy=${o}
    >
      <div class="item-head">
        <span class="badge warning">${s.possibleDuplicate}</span>
      </div>
      <h3 class="subject" id=${a}>
        ${p(s.suggestionTitle,{parcel:Ze(e.parcel,r).title})}
      </h3>
      <p class="subject-lines">${this._renderLines(e.parcel)}</p>
      ${u?l`<p class="meta">${p(s.reasonIs,{reason:u})}</p>`:c}
      <p class="hint">${s.suggestionHint}</p>
      <ul class="candidates">
        ${g.map(m=>{let f=ht(m,r);return l`<li class="candidate">
            <span class="grow">${this._renderLines(m)}</span>
            <button
              type="button"
              class="btn"
              aria-label=${p(s.mergeSuggestedLabel,{candidate:f,title:d})}
              aria-disabled=${o}
              @click=${()=>this._decide(e,"suggestion/accept",{suggestion_id:e.id,parcel_id:m.id},_=>({parcels:td(_,[m.id,e.parcel.id]),message:s.reviewDoneMerged}))}
            >
              ${s.mergeSuggested}
            </button>
          </li>`})}
      </ul>
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-label=${p(s.keepApartLabel,{title:d})}
          aria-disabled=${o}
          @click=${()=>this._decide(e,"suggestion/dismiss",{suggestion_id:e.id},()=>({parcels:[e.parcel.id],message:s.reviewDoneKeptApart}))}
        >
          ${s.keepApart}
        </button>
      </div>
    </article>`}_renderLines(e){let n=Ze(e,this.locale),r=pt(e,this.locale);return l`<span class="block"><strong>${n.title}</strong> · ${n.when}</span>
      <span class="meta block">${n.carrier}</span>
      ${r?l`<span class="meta block">${r}</span>`:c}
      ${n.emails?l`<span class="meta block">${n.emails}</span>`:c}
      <span class="meta block items-line">${n.items??n.noItems}</span>`}_renderStatus(e){let n=this._status?.tab===e?this._status:null;return l`<div class="action-status" role="status">
      ${n?l`<div class="alert">
            <ha-icon icon=${n.icon} aria-hidden="true"></ha-icon>
            <span class="grow">${n.text}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${s.dismissMessage}
              title=${s.dismissMessage}
              @click=${this._dismissStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}_renderFilteredList(e){return l`${this._renderStatus("filtered")}
      <p class="hint filtered-hint">${s.filteredHint}</p>
      ${e.length?l`${this._renderClearAll()}
            <div class="items">
            ${B(e,n=>n.id,(n,r)=>this._renderFilteredItem(n,r))}
          </div>`:l`<p class="empty">${s.emptyFiltered}</p>`}
      ${this._renderIgnoredSenders()}`}_renderIgnoredSenders(){let e=this._ignoredSenders();return e.length?l`<section class="ignored" aria-labelledby="ignored-senders-title">
      <h3 class="section-label" id="ignored-senders-title">${s.ignoredSenders}</h3>
      <p class="hint">${s.ignoredSendersHint}</p>
      <ul class="candidates">
        ${B(e,n=>n.domain,n=>{let r=_t(n.domain),i=this._busyItems.has(r)?"true":"false";return l`<li
              class="ignored-sender"
              tabindex="-1"
              data-item-id=${r}
              aria-busy=${i}
            >
              <div class="candidate">
                <span class="grow">${n.domain}</span>
                <button
                  type="button"
                  class="btn"
                  aria-label=${p(s.stopIgnoringLabel,{domain:n.domain})}
                  aria-disabled=${i}
                  @click=${()=>{this._unignore(n.domain)}}
                >
                  ${s.stopIgnoring}
                </button>
              </div>
              ${this._renderError(r)}
            </li>`})}
      </ul>
    </section>`:c}_renderClearAll(){return this._confirmClearAll?l`<div
      class="confirm"
      role="group"
      aria-labelledby="clear-all-question"
      @keydown=${this._onConfirmKeyDown}
    >
      <p id="clear-all-question">${s.clearAllQuestion}</p>
      <div class="row-actions">
        <button type="button" class="btn danger primary" @click=${this._clearAll}>
          ${s.clearAll}
        </button>
        <button type="button" class="btn" id="clear-all-cancel" @click=${this._cancelClearAll}>
          ${s.cancel}
        </button>
      </div>
    </div>`:l`<div class="row-actions clear-all">
        <button type="button" class="btn" id="clear-all" @click=${this._askClearAll}>
          ${s.clearAll}
        </button>
      </div>`}_renderHead(e,n,r=c){let i=co({subject:e.subject,removed:e.removed===!0});return l`<div class="item-head">
        <span class="sender">${e.sender||e.sender_domain}</span>${r}
      </div>
      <h3 class="subject" id=${n}>${i}</h3>`}_renderError(e){let n=this._itemErrors.get(e);return n?l`<div class="alert error" role="alert">
          <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${n}</span>
        </div>`:c}_renderReviewItem(e,n){let r=this.locale,i=this._busyItems.has(e.id),o=this._editing===e.id,a=`review-subject-${n}`,d=e.received??e.created,u=ki(e.reason),h=[d?p(s.receivedOn,{date:N(d,r)}):"",e.mailbox_owner?p(s.mailboxOf,{owner:e.mailbox_owner}):"",u?p(s.reasonIs,{reason:u}):""].filter(Boolean),g=e.source==="ai"?l`<span class="badge ai" title=${s.aiSuggestionLabel}>
            ${s.aiBadge}<span class="sr-only">, ${s.aiSuggestionLabel}</span>
          </span>`:c;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${a}
      aria-busy=${i?"true":"false"}
    >
      ${this._renderHead(e,a,g)}
      ${h.length?l`<p class="meta">${h.join(" \xB7 ")}</p>`:c}
      ${e.authenticated?c:l`<div class="alert warning">
            <ha-icon icon="mdi:shield-alert-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              <strong class="block">${s.unverifiedSender}</strong>
              ${e.trusted_sender?p(s.trustedSenderNote,{domain:mn(e)}):s.unverifiedSenderHint}
            </span>
          </div>`}
      ${e.checks?this._renderChecks(e.checks):c}
      ${e.errors.length?this._renderFailedChecks(e.errors):c}
      ${e.notes.length?this._renderNotes(e.notes):c}
      ${o?this._renderEditForm(e,i):this._renderSuggestion(e.suggestion)}
      ${this._renderError(e.id)} ${o?c:this._renderReviewActions(e,i)}
    </article>`}_renderChecks(e){return l`<details class="checks">
      <summary>${s.senderChecks}</summary>
      <dl class="facts">
        ${lo(e).map(([n,r])=>l`<dt>${n}</dt><dd>${r}</dd>`)}
      </dl>
    </details>`}_renderFailedChecks(e){return l`<details class="checks">
      <summary>${s.failedChecks}</summary>
      <ul class="codes">
        ${e.map(n=>{let r=xi(n);return l`<li><code>${n}</code>${r?`: ${r}`:c}</li>`})}
      </ul>
    </details>`}_renderNotes(e){return l`<details class="checks">
      <summary>${s.aiNotes}</summary>
      <p class="hint">${s.aiNotesHint}</p>
      <ul class="codes">
        ${e.map(n=>{let r=$i(n);return l`<li><code>${n}</code>${r?`: ${r}`:c}</li>`})}
      </ul>
    </details>`}_renderSuggestion(e){if(!e)return l`<p class="hint section-label">${s.noSuggestion}</p>`;let n=this.locale,r=M(e),i=[[s.fieldKind,ct(e.kind)||null],[s.fieldMerchant,e.merchant],[s.fieldCarrier,A({carrier:e.carrier,carrier_name:null})],[s.fieldTrackingNumbers,e.tracking_numbers.join(", ")||null],[s.fieldOrderNumbers,e.order_numbers.join(", ")||null],[s.fieldReference,e.reference],[e.kind==="customer_return"?s.pickup:s.expected,r?P(r.start,r.end,n,Jl):null],[s.timeWindow,q(e.window_start,e.window_end,n)],[s.pickupPoint,e.pickup_point],[s.pickupCode,e.pickup_code],[s.items,e.items.length?l`<ul>
              ${e.items.map(o=>l`<li>${o}</li>`)}
            </ul>`:null]];return l`<p class="section-label">${s.suggestion}</p>
      <dl class="facts">
        ${i.filter(([,o])=>o!==null&&o!=="").map(([o,a])=>l`<dt>${o}</dt><dd>${a}</dd>`)}
      </dl>`}_renderReviewActions(e,n){let r=n?"true":"false",i=mn(e),o=Zl(e),a=e.known_sender?s.dismissKnownHint:e.free_mail?s.dismissFreeMailHint:null,d=`dismiss-hint-${e.id}`;return l`<div class="row-actions">
      ${o?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${r}
            @click=${()=>this._accept(e)}
          >
            ${s.accept}
          </button>`:c}
      <button
        type="button"
        class=${o?"btn":"btn primary"}
        data-edit
        aria-disabled=${r}
        @click=${()=>this._startEdit(e)}
      >
        ${s.edit}
      </button>
      <button
        type="button"
        class="btn"
        aria-describedby=${a?d:c}
        aria-disabled=${r}
        @click=${()=>this._command(e.id,"review/dismiss",{review_id:e.id})}
      >
        ${s.dismiss}
      </button>
      ${e.trusted_sender||e.fill||a?c:l`<button
            type="button"
            class="btn"
            data-trust
            title=${p(s.trustSenderHint,{domain:i})}
            aria-disabled=${r}
            aria-expanded=${e.authenticated?c:this._confirmTrust===e.id?"true":"false"}
            @click=${()=>this._askTrust(e)}
          >
            ${s.trustSender}
          </button>`}
      ${a?c:l`<button
            type="button"
            class="btn danger"
            data-ignore
            title=${p(s.ignoreSenderHint,{domain:i})}
            aria-disabled=${r}
            aria-expanded=${this._confirmIgnore===e.id?"true":"false"}
            @click=${()=>this._askIgnore(e)}
          >
            ${s.ignoreSender}
          </button>`}
    </div>
    ${a?l`<p class="hint" id=${d}>${p(a,{domain:i})}</p>`:c}
    ${this._confirmTrust===e.id?this._renderTrustConfirm(e,i,n):c}
    ${this._confirmIgnore===e.id?this._renderIgnoreConfirm(e,i,n):c}`}_renderIgnoreConfirm(e,n,r){let i=`ignore-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${i}
      @keydown=${o=>this._onIgnoreKeyDown(o,e.id)}
    >
      <p id=${i}>${p(s.ignoreQuestion,{domain:n})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${r?"true":"false"}
          @click=${()=>this._ignore(e)}
        >
          ${p(s.ignoreConfirm,{domain:n})}
        </button>
        <button
          type="button"
          class="btn"
          data-ignore-cancel
          @click=${()=>this._cancelIgnore(e.id)}
        >
          ${s.cancel}
        </button>
      </div>
    </div>`}_renderTrustConfirm(e,n,r){let i=`trust-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${i}
      @keydown=${o=>this._onTrustKeyDown(o,e.id)}
    >
      <p id=${i}>${p(s.trustQuestion,{domain:n})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${r?"true":"false"}
          @click=${()=>{this._trust(e)}}
        >
          ${p(s.trustConfirm,{domain:n})}
        </button>
        <button type="button" class="btn" data-trust-cancel @click=${()=>this._cancelTrust(e.id)}>
          ${s.cancel}
        </button>
      </div>
    </div>`}_renderEditForm(e,n){let r=this._editForm,i=this._editProblem,o=Object.keys(Ct).filter(h=>!Xl.has(h)||h===r.kind);o.includes(r.kind)||o.unshift(r.kind);let a=Et();r.carrier&&!Object.hasOwn(he,r.carrier)&&a.unshift({id:r.carrier,name:r.carrier});let d=(h,g,m="text")=>{let f=i?.field===h;return l`<label class="field">
        <span class="field-label">${g}</span>
        <input
          type=${m}
          name=${h}
          autocomplete="off"
          .value=${D(r[h])}
          aria-invalid=${f?"true":"false"}
          aria-describedby=${f?"edit-error":c}
          @input=${this._onEditInput}
        />
      </label>`},u=(h,g,m)=>l`<label class="field">
      <span class="field-label">${g}</span>
      <textarea
        name=${h}
        rows="2"
        autocomplete="off"
        spellcheck="false"
        .value=${D(r[h])}
        aria-describedby=${m}
        @input=${this._onEditInput}
      ></textarea>
    </label>`;return l`<form id="edit-form" class="edit-form" novalidate @submit=${this._submitEdit}>
      <div class="form-grid">
        <label class="field">
          <span class="field-label">${s.fieldKind}</span>
          <select name="kind" data-first @change=${this._onEditInput}>
            ${o.map(h=>l`<option value=${h} ?selected=${h===r.kind}>
                  ${ct(h)||h}
                </option>`)}
          </select>
        </label>
        ${d("merchant",s.fieldMerchant)}
        <label class="field">
          <span class="field-label">${s.fieldCarrier}</span>
          <select name="carrier" @change=${this._onEditInput}>
            <option value="" ?selected=${r.carrier===""}>${s.carrierUnknown}</option>
            ${a.map(h=>l`<option value=${h.id} ?selected=${h.id===r.carrier}>
                  ${h.name}
                </option>`)}
          </select>
        </label>
        <div class="field">
          ${u("tracking_numbers",s.fieldTrackingNumbers,"edit-hint-tracking")}
          <p class="hint" id="edit-hint-tracking">${s.hintList}</p>
        </div>
        <div class="field">
          ${u("order_numbers",s.fieldOrderNumbers,"edit-hint-orders")}
          <p class="hint" id="edit-hint-orders">${s.hintList}</p>
        </div>
        ${d("reference",s.fieldReference)}
        ${d("eta_start",s.fieldEtaStart,"date")}
        ${d("eta_end",s.fieldEtaEnd,"date")}
        ${d("window_start",s.fieldWindowStart,"time")}
        ${d("window_end",s.fieldWindowEnd,"time")}
        ${d("pickup_point",s.fieldPickupPoint)}
        ${d("pickup_code",s.fieldPickupCode)}
        <label class="field wide">
          <span class="field-label">${s.fieldItems}</span>
          <textarea
            name="items"
            rows="3"
            .value=${D(r.items)}
            aria-describedby="edit-hint-items"
            @input=${this._onEditInput}
          ></textarea>
          <span class="hint" id="edit-hint-items">${s.hintItems}</span>
        </label>
      </div>
      ${i?l`<div class="alert error" id="edit-error" role="alert">
            <span class="grow">${i.message}</span>
          </div>`:c}
      <div class="row-actions">
        <button type="submit" class="btn primary" aria-disabled=${n?"true":"false"}>
          ${s.acceptWithChanges}
        </button>
        <button type="button" class="btn" @click=${()=>this._cancelEdit(e.id)}>
          ${s.cancel}
        </button>
      </div>
    </form>`}_renderFilteredItem(e,n){let r=`filtered-subject-${n}`,i=e.received??e.created,o=this._busyItems.has(e.id);return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${r}
      aria-busy=${o?"true":"false"}
    >
      ${this._renderHead(e,r)}
      ${i?l`<p class="meta">
            ${p(s.receivedOn,{date:N(i,this.locale)})}
          </p>`:c}
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-disabled=${o?"true":"false"}
          @click=${()=>this._command(e.id,"review/restore",{filtered_id:e.id})}
        >
          ${s.restore}
        </button>
        <button
          type="button"
          class="btn"
          title=${s.clearHint}
          aria-disabled=${o?"true":"false"}
          @click=${()=>this._command(e.id,"filtered/clear",{filtered_id:e.id})}
        >
          ${s.clear}
        </button>
      </div>
    </article>`}_selectTab(e,n){this._tab=e,n&&this.updateComplete.then(()=>this.renderRoot.querySelector(`#tab-${e}`)?.focus())}_onTabClick(e){let n=e.currentTarget.dataset.tab;this._selectTab(n,!1)}_onTabKeyDown(e){let n=rt.indexOf(this._tab),r=getComputedStyle(e.currentTarget).direction==="rtl",i;switch(e.key){case"ArrowRight":i=n+(r?-1:1);break;case"ArrowLeft":i=n+(r?1:-1);break;case"Home":i=0;break;case"End":i=rt.length-1;break;default:return}e.preventDefault();let o=rt[(i+rt.length)%rt.length];o&&this._selectTab(o,!0)}_focusAfterUpdate(e){this.updateComplete.then(()=>this.renderRoot.querySelector(e)?.focus())}_askClearAll(){this._confirmClearAll=!0,this._focusAfterUpdate("#clear-all-cancel")}_cancelClearAll(){this._confirmClearAll=!1,this._focusAfterUpdate("#clear-all")}_onConfirmKeyDown(e){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelClearAll())}async _clearAll(){let e=this.hass,n=this._visibleLists()?.filtered.map(r=>r.id)??[];if(!(!e||this._clearingAll||!n.length)){this._clearingAll=!0,this._confirmClearAll=!1,this._hidden=Xn(this._hidden,n),this._focusAfterUpdate("#panel-filtered");try{await j(e,"filtered/clear_all"),this._hidden=er(this._hidden,n,this.snapshot,r=>this._listed(r))}catch(r){this._hidden=Jn(this._hidden,n),this.showActionError(p(s.actionFailed,{message:re(r)}))}finally{this._clearingAll=!1}}}_focusInItem(e,n){this.updateComplete.then(()=>{let r=this.renderRoot.querySelector(`[data-item-id="${CSS.escape(e)}"]`);(r?.querySelector(n)??r)?.focus()})}_startEdit(e){this._busyItems.has(e.id)||(this._editing=e.id,this._editForm=Tn(e.suggestion),this._editProblem=null,this._itemErrors=cr(this._itemErrors,e.id),this._focusInItem(e.id,"[data-first]"))}_cancelEdit(e){this._editing=null,this._editProblem=null,this._focusInItem(e,"[data-edit]")}_onEditInput(e){let n=e.currentTarget,r=n.name;this._editForm={...this._editForm,[r]:n.value},this._editProblem=null}_submitEdit(e){e.preventDefault();let n=this._editing;if(n===null||this._busyItems.has(n))return;let r=It(this._editForm);if(r){this._editProblem=r,this._focusInItem(n,`[name="${r.field}"]`);return}this._command(n,"review/accept",{review_id:n,overrides:di(this._editForm)},{onSuccess:()=>{this._editing===n&&(this._editing=null)}})}_accept(e){this._command(e.id,"review/accept",{review_id:e.id})}_askTrust(e){if(!this._busyItems.has(e.id)){if(this._confirmIgnore=null,e.authenticated){this._trust(e);return}this._confirmTrust=e.id,this._focusInItem(e.id,"[data-trust-cancel]")}}_cancelTrust(e){this._confirmTrust=null,this._focusInItem(e,"[data-trust]")}_onTrustKeyDown(e,n){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelTrust(n))}async _trust(e){let n=mn(e);this._confirmTrust=null,this._status=null,this._focusInItem(e.id,"[data-trust]"),await this._command(e.id,"review/trust_sender",{review_id:e.id},{hide:!1,onSuccess:r=>{let i=r??{};this._status={icon:"mdi:shield-check-outline",text:so({domain:i.domain??n,added:i.added??0,rechecking:i.rechecking??0,kept:i.kept??0}),tab:"review"}}})}_askIgnore(e){this._busyItems.has(e.id)||(this._confirmTrust=null,this._confirmIgnore=e.id,this._focusInItem(e.id,"[data-ignore-cancel]"))}_cancelIgnore(e){this._confirmIgnore=null,this._focusInItem(e,"[data-ignore]")}_onIgnoreKeyDown(e,n){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelIgnore(n))}_ignore(e){let n=mn(e);this._confirmIgnore=null,this._status=null,this._command(e.id,"review/ignore_sender",{review_id:e.id},{onSuccess:r=>{let i=r??{};this._status={icon:"mdi:email-off-outline",text:p(s.ignoreDone,{domain:typeof i.domain=="string"&&i.domain?i.domain:n}),tab:"review"}}})}async _unignore(e){let n=_t(e);this._status=null,await this._command(n,"sender/unignore",{domain:e},{onSuccess:r=>{this._status={icon:"mdi:email-check-outline",text:p(s.unignoreDone,{domain:zs(r).domain||e}),tab:"filtered"}}})}async _retryUnread(){this._status=null,await this._command(ge,"mail/retry_failed",{},{hide:!1,onSuccess:e=>{this._status={icon:"mdi:email-sync-outline",text:ao(Us(e)),tab:"review"}}})}async _dismissUnread(){await this._command(ge,"mail/dismiss_failed",{})}_dismissStatus(){this._status=null,this.keepFocus(()=>this.messageFocusTarget())}messageFocusTarget(){return this.renderRoot.querySelector(`#panel-${this._shownTab()}`)}_decide(e,n,r,i){if(!this.hass||this._busyItems.has(e.id)||this._hidden.has(e.id))return;this._admin()||(this._status=null);let o=null,a=this._command(e.id,n,r,{onSuccess:d=>{o=i(d)}}).then(()=>o);this._decision={suggestionId:e.id,done:a}}_settleDecision(){let e=this._decision;e&&this._hasContent()&&!this.snapshot?.merge_suggestions.some(n=>n.id===e.suggestionId)&&(this._decision=null)}_startsHandOff(){return!this._handingOff&&!this._staying&&!this.hidden&&!this._hasContent()&&!!(this.shadowRoot?.activeElement||this._decision!==null&&nt())}async _handOff(){let e=this._decision,n=e?await e.done:null;if(this._decision===e&&(this._decision=null),await new Promise(i=>setTimeout(i,0)),!this.isConnected||this._hasContent()||!this.shadowRoot?.activeElement&&!nt()){this._handingOff=!1;return}let r=n?.message??s.reviewDoneNothing;po({parcels:n?.parcels??[],message:r})||(n&&(this._status={icon:"mdi:check",text:n.message,tab:"review"}),this._staying=!0,this.keepFocus(()=>this.messageFocusTarget())),this._handingOff=!1}async _command(e,n,r,{hide:i=!0,onSuccess:o}={}){let a=this.hass;if(!(!a||this._busyItems.has(e)||this._hidden.has(e))){this._busyItems=new Set([...this._busyItems,e]),this._itemErrors=cr(this._itemErrors,e),i&&(this._hidden=Xn(this._hidden,[e]));try{let d=await j(a,n,r);i&&(this._hidden=er(this._hidden,[e],this.snapshot,u=>this._listed(u))),o?.(d)}catch(d){this._hidden=Jn(this._hidden,[e]);let u=p(s.actionFailed,{message:re(d)});this._listed(e)?this._itemErrors=new Map([...this._itemErrors,[e,u]]):this.showActionError(u)}finally{let d=new Set(this._busyItems);d.delete(e),this._busyItems=d}}}};F("parcels-review-card",ur);ve("parcels-review-card",s.reviewCardName,s.reviewCardDescription);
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
