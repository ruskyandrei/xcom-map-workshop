// A redraw can replace materials while the GPU compiles their programs. Three's compileAsync
// polls a missing program in that case, throwing inside a timer and leaving the promise pending.
// Check only live programs and keep each poll inside the async function so errors reach its caller.
export async function warmShaders(renderer, scene, camera) {
  const pending = renderer.compile(scene, camera);
  const pause = () => new Promise(resolve => setTimeout(resolve, 10));
  if (!renderer.extensions.has('KHR_parallel_shader_compile')) await pause();
  while (pending.size) {
    for (const material of pending) {
      const program = renderer.properties.has(material) && renderer.properties.get(material).currentProgram;
      if (!program || program.isReady()) pending.delete(material);
    }
    if (pending.size) await pause();
  }
  return scene;
}
