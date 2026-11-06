'use strict';
function formatMoney(value){return value.toFixed(2);}
function render(body,version){
 const invoice=JSON.parse(body);
 if(version==='C1')invoice.total.amount=Number(invoice.total.amount);
 else if(version!=='C0')throw Error('Unknown consumer version');
 return invoice.total.currency+' '+formatMoney(invoice.total.amount);
}
module.exports={render};
