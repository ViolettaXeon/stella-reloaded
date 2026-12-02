//! Clipboard commands remain unavailable until an Android provider is added.

use std::io::{Error, ErrorKind, Result};

pub(crate) struct Clipboard;

impl Clipboard {
    pub(crate) fn new() -> Result<Self> {
        Err(Error::new(ErrorKind::Unsupported, "Android clipboard is not configured"))
    }

    pub(crate) fn get_text(&mut self) -> Result<String> {
        Err(Error::new(ErrorKind::Unsupported, "Android clipboard is not configured"))
    }

    pub(crate) fn set_text(&mut self, _text: String) -> Result<()> {
        Err(Error::new(ErrorKind::Unsupported, "Android clipboard is not configured"))
    }
}
