// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: deposit plus a withdrawal through a checked call.
contract Vault {
    mapping(address => uint256) public balances;
    function deposit() external payable { balances[msg.sender] += msg.value; }
    function withdraw() external {
        uint256 a = balances[msg.sender];
        balances[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
}
