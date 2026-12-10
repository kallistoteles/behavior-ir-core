struct Budget(usize);
impl Write for Budget {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        if bytes.len() > MAX_ENCODED_BYTES - self.0 {
            return Err(std::io::Error::other("candidate memo budget"));
        }
        self.0 += bytes.len();
        Ok(bytes.len())
    }
    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}
fn eligible(pre_codec_content: Option<&Json>, candidate: &GovernanceCandidate) -> bool {
    if pre_codec_content.is_none()
        && let Some(bytes) = candidate.memo_encoded_len()
    {
        return bytes <= MAX_ENCODED_BYTES;
    }
    let content = pre_codec_content.unwrap_or_else(|| candidate.content());
    let mut budget = Budget(0);
    serde_json::to_writer(&mut budget, content).is_ok()
        && serde_json::to_writer(&mut budget, candidate.as_json_ref()).is_ok()
}
