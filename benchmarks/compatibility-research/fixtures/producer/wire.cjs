'use strict';
function response(version,amount=12.5){
 if(version==='P0')return JSON.stringify({total:{amount,currency:'USD'}});
 if(version==='P1')return JSON.stringify({total:{amount:String(amount),currency:'USD'}});
 throw Error('Unknown producer version');
}
module.exports={response};
