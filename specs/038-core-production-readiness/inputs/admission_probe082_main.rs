mod admission_probe082;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut output = std::io::BufWriter::new(std::io::stdout().lock());
    admission_probe082::cli(
        std::env::args().skip(1),
        |path| std::fs::read(path),
        &mut output,
    )
}
