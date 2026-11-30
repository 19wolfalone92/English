use jni::{JNIEnv, objects::{JClass,JByteArray,JLongArray}, sys::{jbyteArray,jlongArray}};
use tokenizers::Tokenizer;
use std::panic::{catch_unwind,AssertUnwindSafe};

fn bytes(env: &mut JNIEnv, a: &JByteArray) -> Result<String,String> {
    let b=env.convert_byte_array(a).map_err(|e|e.to_string())?;
    String::from_utf8(b).map_err(|e|e.to_string())
}
fn error(env:&mut JNIEnv, message:&str) {
    if !env.exception_check().unwrap_or(true) { let _=env.throw_new("java/io/IOException",message); }
}
#[no_mangle]
pub extern "system" fn Java_com_wolfie_english_ExactTokenizer_encodeNative(mut env:JNIEnv,_:JClass,path:JByteArray,input:JByteArray)->jlongArray {
    let res=catch_unwind(AssertUnwindSafe(||->Result<jlongArray,String>{
        let path=bytes(&mut env,&path)?;
        let text=bytes(&mut env,&input)?;
        if text.len()>4096{return Err("Tokenizer input limit".into());}
        let tok=Tokenizer::from_file(path).map_err(|e|e.to_string())?;
        let enc=tok.encode(text,true).map_err(|e|e.to_string())?;
        let ids:Vec<i64>=enc.get_ids().iter().map(|&x|i64::from(x)).collect();
        if ids.len()>512{return Err("Tokenizer output limit".into());}
        let a=env.new_long_array(ids.len() as i32).map_err(|e|e.to_string())?;
        env.set_long_array_region(&a,0,&ids).map_err(|e|e.to_string())?;
        Ok(a.into_raw())
    }));
    match res {Ok(Ok(a))=>a,Ok(Err(e))=>{error(&mut env,&e);std::ptr::null_mut()},Err(_)=>{error(&mut env,"Tokenizer panic");std::ptr::null_mut()}}
}
#[no_mangle]
pub extern "system" fn Java_com_wolfie_english_ExactTokenizer_decodeNative(mut env:JNIEnv,_:JClass,path:JByteArray,ids:JLongArray)->jbyteArray {
    let res=catch_unwind(AssertUnwindSafe(||->Result<jbyteArray,String>{
        let path=bytes(&mut env,&path)?;
        let n=env.get_array_length(&ids).map_err(|e|e.to_string())?;
        if n>512{return Err("Tokenizer decode limit".into());}
        let mut v=vec![0i64;n as usize];
        env.get_long_array_region(&ids,0,&mut v).map_err(|e|e.to_string())?;
        let v:Vec<u32>=v.into_iter().map(|x|u32::try_from(x).map_err(|e|e.to_string())).collect::<Result<_,_>>()?;
        let tok=Tokenizer::from_file(path).map_err(|e|e.to_string())?;
        let text=tok.decode(&v,true).map_err(|e|e.to_string())?;
        Ok(env.byte_array_from_slice(text.as_bytes()).map_err(|e|e.to_string())?.into_raw())
    }));
    match res {Ok(Ok(a))=>a,Ok(Err(e))=>{error(&mut env,&e);std::ptr::null_mut()},Err(_)=>{error(&mut env,"Tokenizer panic");std::ptr::null_mut()}}
}
