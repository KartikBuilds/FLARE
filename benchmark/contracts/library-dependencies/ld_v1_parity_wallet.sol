// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE (Parity pattern): wallet holds ETH; all logic lives behind delegatecall to a fixed library.
contract WalletLibrary {
    address public owner;
    function initWallet(address o) public { owner = o; }
    function kill(address payable to) external { selfdestruct(to); }
    function execute(address payable to, uint256 v) external { to.transfer(v); }
}
contract Wallet {
    address constant LIB = address(uint160(0xBEEF));
    receive() external payable {}
    fallback() external payable {
        (bool ok, ) = LIB.delegatecall(msg.data);
        require(ok);
    }
}
