use forma_core::Scene;
use forma_lang::{eval_script, Dialect};
use std::{env, fs};

fn main() {
    let source_path = env::args().nth(1).expect("source path");
    let output_path = env::args().nth(2).expect("output path");
    let source = fs::read_to_string(source_path).expect("read source");
    let mut scene = Scene::new();
    scene.strict_manifold = true;
    scene.allow_fs_import = false;

    let initial = eval_script(&mut scene, Dialect::Pipe, &source).expect("evaluate assembly");
    assert!(initial.ok);
    assert_eq!(scene.part_names(), ["base", "cap"]);
    assert_eq!(scene.get_invariants("base").unwrap().genus, 2);
    let bytes = scene.export_scene_glb_bytes(true).expect("export GLB");
    assert_eq!(&bytes[..4], b"glTF");

    let invalid = "staged = box(1,1,1)\ninvalid = absent()";
    let error = eval_script(&mut scene, Dialect::Pipe, invalid).expect_err("invalid edit must fail");
    assert_eq!(scene.part_names(), ["base", "cap"]);
    assert_eq!(bytes, scene.export_scene_glb_bytes(true).unwrap());

    fs::write(output_path, &bytes).expect("write GLB");
    println!("strict parts=2 base_genus=2 bytes={} rollback=byte-identical", bytes.len());
    println!("rollback input error: {error}");
}
